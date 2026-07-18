"""Fills in the Markdown prompt templates under ``prompts/`` with data from
a loaded ``ContentPackage`` (and, for the storyboard, an already-generated
``LongVideoScript``).

Templates use ``string.Template``'s ``$identifier`` substitution (stdlib,
no Jinja2 dependency) -- matching the source project's own
minimal-dependency approach. Prompts are never embedded in Python code (see
dev instructions section 16): every ``$placeholder`` here maps to a
templates/*.md file the caller can read and edit without touching code.
"""

from __future__ import annotations

from pathlib import Path
from string import Template

from content_studio.models import ContentPackage, LongVideoScript

# Assumes the dev/editable-install layout this prototype ships as: prompts/
# lives at the repo root, next to src/, not packaged inside the wheel. See
# README "プロトタイプの制限".
_DEFAULT_PROMPTS_DIR = Path(__file__).resolve().parents[2] / "prompts"


def _load_template(name: str, prompts_dir: Path) -> Template:
    path = prompts_dir / name
    return Template(path.read_text(encoding="utf-8"))


def _sections_text(package: ContentPackage) -> str:
    lines = []
    for section in package.chapter.sections:
        lines.append(f"### {section.title} (id: {section.id})")
        lines.append(section.explanation)
        if section.key_terms:
            lines.append(f"重要語: {', '.join(section.key_terms)}")
        lines.append("")
    return "\n".join(lines).strip() or "（本文セクションはありません）"


def _misconceptions_text(package: ContentPackage) -> str:
    items = [m for section in package.chapter.sections for m in section.misconceptions]
    if not items:
        return "（この章に登録されたよくある誤解はありません）"
    return "\n".join(f"- {m}" for m in items)


def _visuals_text(visuals) -> str:
    if not visuals:
        return "（この章に紐づく図解はありません）"
    return "\n".join(f"- id: {v.id} / 種類: {v.type} / キャプション: {v.caption}" for v in visuals)


def _claims_text(claims) -> str:
    if not claims:
        return "（この章に紐づく主張文はありません）"
    return "\n".join(f"- id: {c.id} / 出典: {c.source} / 本文: {c.text}" for c in claims)


def build_long_video_script_prompt(
    package: ContentPackage,
    *,
    audience: str = "ネットワークを初めて学ぶ人",
    tone: str = "やさしく、具体的で、落ち着いた説明",
    prompts_dir: Path = _DEFAULT_PROMPTS_DIR,
) -> str:
    template = _load_template("long_video_script.md", prompts_dir)
    return template.substitute(
        chapter_title=package.chapter.title,
        learning_goal="\n".join(f"- {g}" for g in package.chapter.learning_goal) or "（未設定）",
        core_message=package.chapter.core_message or "（未設定）",
        sections_text=_sections_text(package),
        misconceptions_text=_misconceptions_text(package),
        visuals_text=_visuals_text(package.chapter_visuals()),
        claims_text=_claims_text(package.chapter_claims()),
        content_id=f"{package.manifest.project}-{package.chapter.id}",
        audience=audience,
        language=package.manifest.language or "ja",
        tone=tone,
        source_chapter=package.chapter.id,
    )


def build_short_video_script_prompt(
    package: ContentPackage,
    *,
    prompts_dir: Path = _DEFAULT_PROMPTS_DIR,
) -> str:
    template = _load_template("short_video_script.md", prompts_dir)
    return template.substitute(
        chapter_title=package.chapter.title,
        core_message=package.chapter.core_message or "（未設定）",
        misconceptions_text=_misconceptions_text(package),
        sections_text=_sections_text(package),
        content_id=f"{package.manifest.project}-{package.chapter.id}",
        source_chapter=package.chapter.id,
    )


def build_storyboard_prompt(
    long_script: LongVideoScript,
    package: ContentPackage,
    *,
    prompts_dir: Path = _DEFAULT_PROMPTS_DIR,
) -> str:
    scenes_lines = []
    for scene in long_script.scenes:
        scenes_lines.append(f"### {scene.id} (role: {scene.role}, duration: {scene.estimated_duration_seconds}s)")
        scenes_lines.append(f"narration: {scene.narration}")
        scenes_lines.append(f"visual_intent: {scene.visual_intent}")
        if scene.on_screen_text:
            scenes_lines.append(f"on_screen_text: {', '.join(scene.on_screen_text)}")
        scenes_lines.append("")

    template = _load_template("storyboard.md", prompts_dir)
    return template.substitute(
        scenes_text="\n".join(scenes_lines).strip(),
        visuals_text=_visuals_text(package.chapter_visuals()),
    )
