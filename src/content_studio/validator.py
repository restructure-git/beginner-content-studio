"""Input and output validation.

Every function here returns a ``list[str]`` of human-readable problems
(empty == valid) rather than raising -- matching the source project's own
``validate_project`` convention -- so the CLI's ``validate`` subcommand can
show everything wrong in one pass instead of stopping at the first issue.

Section numbers in comments refer to the dev instructions (section 17).
"""

from __future__ import annotations

from pathlib import Path

from content_studio.models import ContentPackage, LongVideoScript, ShortVideoScript, Storyboard

REQUIRED_OUTPUT_FILES = (
    "long-video-script.yaml",
    "short-video-script.yaml",
    "storyboard.yaml",
    "preview.md",
)

# Loose sanity bounds -- these flag "obviously wrong" durations (a script
# that came back as 3 seconds or 3 hours), not a precise runtime estimate.
_LONG_SCRIPT_MIN_SECONDS = 60
_LONG_SCRIPT_MAX_SECONDS = 900
_SHORT_SCRIPT_MIN_SECONDS = 10
_SHORT_SCRIPT_MAX_SECONDS = 120
_SHORT_SCRIPT_MAX_BEATS = 6


def validate_input_package(package: ContentPackage) -> list[str]:
    """"入力"側の追加検証 -- ファイル存在/YAML構文はpackage_loader側で既に確認済み。
    ここではセクション間の参照整合性（visual_refs -> visual-specs）を見る。"""
    issues: list[str] = []
    if not package.chapter.id:
        issues.append("章データに id がありません")
    if not package.chapter.sections:
        issues.append(f"{package.chapter.id}: sections が空です")

    for section in package.chapter.sections:
        for ref in section.visual_refs:
            if package.visual_by_id(ref) is None:
                issues.append(
                    f"{package.chapter.id} セクション '{section.id}': "
                    f"visual_refs '{ref}' に対応する visual-spec がありません"
                )
    return issues


def validate_long_video_script(script: LongVideoScript, package: ContentPackage) -> list[str]:
    issues: list[str] = []

    seen_ids: set[str] = set()
    for scene in script.scenes:
        if scene.id in seen_ids:
            issues.append(f"シーンIDが重複しています: {scene.id}")
        seen_ids.add(scene.id)
        for ref in scene.source_refs:
            if package.claim_by_id(ref) is None:
                issues.append(f"シーン {scene.id}: source_refs '{ref}' に対応する claim がありません")

    if not any(scene.role == "hook" for scene in script.scenes):
        issues.append("長編台本に role=hook のシーンがありません（フックが無い）")
    if not script.recap:
        issues.append("長編台本に recap（まとめ）がありません")

    total = sum(scene.estimated_duration_seconds for scene in script.scenes)
    if not (_LONG_SCRIPT_MIN_SECONDS <= total <= _LONG_SCRIPT_MAX_SECONDS):
        issues.append(
            f"長編台本の想定時間が不自然です: 合計{total}秒 "
            f"（想定範囲: {_LONG_SCRIPT_MIN_SECONDS}〜{_LONG_SCRIPT_MAX_SECONDS}秒）"
        )
    return issues


def validate_short_video_script(script: ShortVideoScript) -> list[str]:
    issues: list[str] = []

    if not script.hook.narration.strip():
        issues.append("ショート台本にフックのナレーションがありません")
    if not script.recap.narration.strip():
        issues.append("ショート台本にまとめのナレーションがありません")
    if not script.beats:
        issues.append("ショート台本にbeatsがありません")
    elif len(script.beats) > _SHORT_SCRIPT_MAX_BEATS:
        issues.append(
            f"ショート台本のbeat数が{len(script.beats)}個あり、"
            f"一つの中心メッセージに絞られていない可能性があります（目安: {_SHORT_SCRIPT_MAX_BEATS}個以下）"
        )

    seen_ids: set[str] = set()
    for beat in script.beats:
        if beat.id in seen_ids:
            issues.append(f"beat IDが重複しています: {beat.id}")
        seen_ids.add(beat.id)

    total = sum(beat.duration_seconds for beat in script.beats)
    if not (_SHORT_SCRIPT_MIN_SECONDS <= total <= _SHORT_SCRIPT_MAX_SECONDS):
        issues.append(
            f"ショート台本の想定時間が不自然です: 合計{total}秒 "
            f"（想定範囲: {_SHORT_SCRIPT_MIN_SECONDS}〜{_SHORT_SCRIPT_MAX_SECONDS}秒）"
        )
    return issues


def validate_storyboard(storyboard: Storyboard, script: LongVideoScript) -> list[str]:
    issues: list[str] = []
    valid_scene_ids = {scene.id for scene in script.scenes}

    seen_frame_ids: set[str] = set()
    for frame in storyboard.frames:
        if frame.id in seen_frame_ids:
            issues.append(f"フレームIDが重複しています: {frame.id}")
        seen_frame_ids.add(frame.id)
        if frame.scene_id not in valid_scene_ids:
            issues.append(f"フレーム {frame.id}: scene_id '{frame.scene_id}' が長編台本に存在しません")

    referenced_scenes = {frame.scene_id for frame in storyboard.frames}
    missing_scenes = valid_scene_ids - referenced_scenes
    if missing_scenes:
        issues.append(f"絵コンテに対応するフレームが無いシーンがあります: {', '.join(sorted(missing_scenes))}")

    return issues


def validate_output_directory(output_dir: Path) -> list[str]:
    """"出力"側: 必須ファイルが揃っているかだけを見る（中身の妥当性は上記の
    validate_*_script/validate_storyboard がオブジェクト単位で担当する）。"""
    issues: list[str] = []
    output_dir = Path(output_dir)
    for name in REQUIRED_OUTPUT_FILES:
        if not (output_dir / name).exists():
            issues.append(f"必須ファイルが生成されていません: {name}")
    return issues
