"""``python -m content_studio <command> ...``

Three commands: ``validate`` (content-package checks only, no generation),
``generate`` (the full pipeline: long script -> short script -> storyboard
-> preview -> report), and ``preview`` (re-render preview.md from
already-generated YAML, no LLM call).
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from content_studio.exceptions import ContentStudioError, LLMError, PackageLoadError
from content_studio.llm_client import LLMClient, MockLLMClient, OllamaLLMClient
from content_studio.models import ContentPackageGap, GenerationReport
from content_studio.output_io import (
    load_long_video_script,
    load_short_video_script,
    load_storyboard,
    write_generation_report,
    write_long_video_script,
    write_short_video_script,
    write_storyboard,
)
from content_studio.package_loader import check_package_structure, load_content_package
from content_studio.preview_renderer import render_preview
from content_studio.storyboard_generator import generate_storyboard
from content_studio.validator import (
    validate_input_package,
    validate_long_video_script,
    validate_short_video_script,
    validate_storyboard,
)
from content_studio.video_script_generator import generate_long_video_script, generate_short_video_script

logger = logging.getLogger("content_studio.cli")


def _detect_content_package_gaps(package) -> list[ContentPackageGap]:
    """A fixed, code-level checklist of information this prototype had to
    default or guess on rather than read from the content-package. This is
    the "improvements needed" output the dev instructions ask for (section
    19) -- deliberately static, not an LLM self-report."""
    gaps: list[ContentPackageGap] = []

    gaps.append(
        ContentPackageGap(
            field="target_audience / reading_level",
            reason="動画の語彙レベル・トーンを決める情報が章データに無く、CLI引数の既定値に頼っている",
            recommendation="manifestまたはchapterへ audience/reading_level を追加することを検討",
        )
    )
    gaps.append(
        ContentPackageGap(
            field="estimated_learning_time",
            reason="動画の目標尺（長編5〜7分など）を自動設計する材料が章データに無い",
            recommendation="章単位の目安学習時間（分）をmanifestまたはchapterへ追加することを検討",
        )
    )
    if not package.chapter_visuals():
        gaps.append(
            ContentPackageGap(
                field="visual-specs (this chapter)",
                reason="この章に紐づくvisual-specsが無く、絵コンテのvisual_sourceが全てgenerated(新規)になる",
                recommendation="図解が無い章でも、書籍側の図解計画(planned_visuals)をvisual-specsへ反映することを検討",
            )
        )
    else:
        thin_visuals = [v for v in package.chapter_visuals() if not v.caption.strip()]
        if thin_visuals:
            gaps.append(
                ContentPackageGap(
                    field="visual-specs.caption",
                    reason="captionが空のvisual-specsがあり、絵コンテがその図の内容を推測するしかない",
                    recommendation="visual-specsに、図が何を示すかの短い説明文(description)を追加することを検討",
                )
            )
    if not package.chapter_claims():
        gaps.append(
            ContentPackageGap(
                field="claims.yaml (this chapter)",
                reason="この章の本文と一致するclaimsが見つからず、source_refsを付けられないシーンが出る可能性がある",
                recommendation="claims.yamlに章ID(chapter_id)を明示的に持たせ、テキスト一致に頼らない突合を可能にすることを検討",
            )
        )
    return gaps


def _make_llm_client(backend: str, model: str, base_url: str, temperature: float) -> LLMClient:
    if backend == "mock":
        return MockLLMClient(response="schema_version: 1\n")
    return OllamaLLMClient(model=model, base_url=base_url, temperature=temperature)


def _cmd_validate(args: argparse.Namespace) -> int:
    package_dir = Path(args.package)
    issues = check_package_structure(package_dir, args.chapter)
    if issues:
        print(f"[NG] content-packageの検証で {len(issues)} 件の問題が見つかりました:")
        for issue in issues:
            print(f"  - {issue}")
        return 1

    try:
        package = load_content_package(package_dir, args.chapter)
    except PackageLoadError as exc:
        print(f"[NG] {exc}")
        return 1

    extra_issues = validate_input_package(package)
    if extra_issues:
        print(f"[NG] content-packageの参照整合性チェックで {len(extra_issues)} 件の問題が見つかりました:")
        for issue in extra_issues:
            print(f"  - {issue}")
        return 1

    print(f"[OK] content-packageは妥当です（章: {args.chapter}）。")
    return 0


def _cmd_generate(args: argparse.Namespace) -> int:
    package_dir = Path(args.package)
    output_dir = Path(args.output)

    structural_issues = check_package_structure(package_dir, args.chapter)
    if structural_issues:
        print(f"[NG] content-packageの検証に失敗しました:")
        for issue in structural_issues:
            print(f"  - {issue}")
        return 1

    try:
        package = load_content_package(package_dir, args.chapter)
    except PackageLoadError as exc:
        print(f"[NG] {exc}")
        return 1

    warnings: list[str] = list(validate_input_package(package))
    validation_errors: list[str] = []
    generated_files: list[str] = []

    llm = _make_llm_client(args.llm, args.model, args.base_url, args.temperature)

    try:
        long_script = generate_long_video_script(package, llm, audience=args.audience, tone=args.tone)
        short_script = generate_short_video_script(package, llm)
        storyboard = generate_storyboard(long_script, package, llm)
    except (LLMError, ContentStudioError) as exc:
        report = GenerationReport(
            status="failed",
            source_package=str(package_dir),
            source_chapter=args.chapter,
            model=args.model if args.llm == "ollama" else "mock",
            warnings=warnings,
            validation_errors=[str(exc)],
            content_package_gaps=_detect_content_package_gaps(package),
        )
        write_generation_report(report, output_dir / "generation-report.json")
        print(f"[NG] 生成に失敗しました: {exc}")
        return 1

    validation_errors.extend(validate_long_video_script(long_script, package))
    validation_errors.extend(validate_short_video_script(short_script))
    validation_errors.extend(validate_storyboard(storyboard, long_script))

    write_long_video_script(long_script, output_dir / "long-video-script.yaml")
    generated_files.append("long-video-script.yaml")
    write_short_video_script(short_script, output_dir / "short-video-script.yaml")
    generated_files.append("short-video-script.yaml")
    write_storyboard(storyboard, output_dir / "storyboard.yaml")
    generated_files.append("storyboard.yaml")

    preview_md = render_preview(long_script, short_script, storyboard, warnings + validation_errors)
    (output_dir / "preview.md").write_text(preview_md, encoding="utf-8")
    generated_files.append("preview.md")

    report = GenerationReport(
        status="success",
        source_package=str(package_dir),
        source_chapter=args.chapter,
        model=args.model if args.llm == "ollama" else "mock",
        generated_files=generated_files,
        warnings=warnings,
        validation_errors=validation_errors,
        content_package_gaps=_detect_content_package_gaps(package),
    )
    write_generation_report(report, output_dir / "generation-report.json")

    print(f"[OK] 生成完了: {output_dir}")
    print(f"  警告: {len(warnings)} / 検証エラー: {len(validation_errors)}")
    if validation_errors:
        print("  検証エラー:")
        for issue in validation_errors:
            print(f"    - {issue}")
    return 0


def _cmd_preview(args: argparse.Namespace) -> int:
    output_dir = Path(args.output)
    long_path = output_dir / "long-video-script.yaml"
    short_path = output_dir / "short-video-script.yaml"
    storyboard_path = output_dir / "storyboard.yaml"

    missing = [p.name for p in (long_path, short_path, storyboard_path) if not p.exists()]
    if missing:
        print(f"[NG] 再生成に必要なファイルがありません: {', '.join(missing)}")
        return 1

    long_script = load_long_video_script(long_path)
    short_script = load_short_video_script(short_path)
    storyboard = load_storyboard(storyboard_path, {scene.id for scene in long_script.scenes})

    # Note: validate_long_video_script's source_refs->claims check needs the
    # original ContentPackage, which `preview` doesn't reload (it only takes
    # --output, per the dev instructions' CLI spec) -- so only the checks
    # that stand on the YAML files alone run here.
    issues: list[str] = []
    issues += validate_short_video_script(short_script)
    issues += validate_storyboard(storyboard, long_script)

    preview_md = render_preview(long_script, short_script, storyboard, issues)
    (output_dir / "preview.md").write_text(preview_md, encoding="utf-8")
    print(f"[OK] preview.md を再生成しました: {output_dir / 'preview.md'}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m content_studio", description="content-packageから初心者向け動画台本・絵コンテを生成するプロトタイプ"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate_parser = subparsers.add_parser("validate", help="content-packageを検証する")
    validate_parser.add_argument("--package", required=True, help="content-packageディレクトリへのパス")
    validate_parser.add_argument("--chapter", required=True, help="例: chapter-01")
    validate_parser.set_defaults(func=_cmd_validate)

    generate_parser = subparsers.add_parser("generate", help="長編/ショート台本・絵コンテ・previewを生成する")
    generate_parser.add_argument("--package", required=True, help="content-packageディレクトリへのパス")
    generate_parser.add_argument("--chapter", required=True, help="例: chapter-01")
    generate_parser.add_argument("--output", required=True, help="出力先ディレクトリ")
    generate_parser.add_argument("--model", default="qwen2.5:14b", help="Ollamaのモデル名")
    generate_parser.add_argument("--llm", choices=["ollama", "mock"], default="ollama")
    generate_parser.add_argument("--base-url", default="http://localhost:11434", help="OllamaのベースURL")
    generate_parser.add_argument("--temperature", type=float, default=0.3)
    generate_parser.add_argument("--audience", default="ネットワークを初めて学ぶ人")
    generate_parser.add_argument("--tone", default="やさしく、具体的で、落ち着いた説明")
    generate_parser.set_defaults(func=_cmd_generate)

    preview_parser = subparsers.add_parser("preview", help="生成済みYAMLからpreview.mdを再生成する")
    preview_parser.add_argument("--output", required=True, help="生成済みYAMLがあるディレクトリ")
    preview_parser.set_defaults(func=_cmd_preview)

    return parser


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
