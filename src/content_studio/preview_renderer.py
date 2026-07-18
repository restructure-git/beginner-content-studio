"""Renders a human-friendly ``preview.md`` from the three generated
objects, so a reviewer doesn't have to read raw YAML to sanity-check a
generation run (dev instructions section 13).
"""

from __future__ import annotations

from content_studio.models import LongVideoScript, ShortVideoScript, Storyboard


def _clean(text: str) -> str:
    """Collapses embedded newlines/extra whitespace into single spaces.

    LLM responses that use YAML folded (``>``) scalars round-trip with a
    trailing newline (and, occasionally, internal wrapping) even though the
    field is meant to render as one line here -- this keeps preview.md
    readable regardless of how the model formatted its YAML."""
    return " ".join(text.split())


def _scene_block(scene) -> str:
    lines = [
        f"### シーン {scene.id}（{scene.role}, 約{scene.estimated_duration_seconds}秒）",
        "",
        f"- **ナレーション**: {_clean(scene.narration)}",
    ]
    if scene.on_screen_text:
        lines.append(f"- **画面表示**: {' / '.join(_clean(t) for t in scene.on_screen_text)}")
    lines.append(f"- **映像指示**: {_clean(scene.visual_intent)}")
    if scene.source_refs:
        lines.append(f"- **出典参照**: {', '.join(scene.source_refs)}")
    if scene.needs_review:
        lines.append(f"- ⚠ **要確認**: {'; '.join(scene.review_notes) or '(理由未記載)'}")
    lines.append("")
    return "\n".join(lines)


def _beat_block(beat) -> str:
    lines = [
        f"- **{beat.id}**（約{beat.duration_seconds}秒）: {_clean(beat.narration)}",
        f"  映像指示: {_clean(beat.visual_intent)}",
    ]
    if beat.needs_review:
        lines.append(f"  ⚠ 要確認: {'; '.join(beat.review_notes) or '(理由未記載)'}")
    return "\n".join(lines)


def _frame_block(frame) -> str:
    ref = frame.visual_source.reference or "(新規生成予定)"
    subjects = ", ".join(_clean(s) for s in frame.subjects) if frame.subjects else "(なし)"
    return (
        f"- **{frame.id}** (scene: {frame.scene_id}, {frame.shot_type}, "
        f"約{frame.duration_seconds}秒, transition: {frame.transition})\n"
        f"  背景: {_clean(frame.background)} / 被写体: {subjects}\n"
        f"  action: {_clean(frame.action)} / visual_source: {frame.visual_source.type}={ref}"
    )


def render_preview(
    long_script: LongVideoScript,
    short_script: ShortVideoScript,
    storyboard: Storyboard,
    issues: list[str],
) -> str:
    m = long_script.metadata
    parts: list[str] = [
        f"# {m.title}",
        "",
        f"- **対象者**: {m.audience}",
        f"- **想定時間**: 約{m.estimated_duration_seconds}秒",
        f"- **トーン**: {m.tone}",
        f"- **元章**: {m.source_chapter}",
        "",
        "## 学習目標",
        "",
        *[f"- {g}" for g in long_script.learning_goal],
        "",
        "## 中心メッセージ",
        "",
        long_script.core_message,
        "",
        "## 長編動画",
        "",
        *[_scene_block(scene) for scene in long_script.scenes],
        "**まとめ**:",
        *[f"- {r}" for r in long_script.recap],
        "",
        f"**次章への問い**: {long_script.next_question}",
        "",
        "## ショート動画",
        "",
        f"- **タイトル**: {short_script.metadata.title}"
        f"（約{short_script.metadata.estimated_duration_seconds}秒、{short_script.metadata.aspect_ratio}）",
        f"- **フック**: {_clean(short_script.hook.narration)}（画面: {_clean(short_script.hook.on_screen_text)}）",
        "",
        *[_beat_block(beat) for beat in short_script.beats],
        "",
        f"**まとめ**: {_clean(short_script.recap.narration)}（画面: {_clean(short_script.recap.on_screen_text)}）",
        "",
        "## 絵コンテ",
        "",
        *[_frame_block(frame) for frame in storyboard.frames],
        "",
        "## 検出された課題",
        "",
    ]
    if issues:
        parts.extend(f"- {issue}" for issue in issues)
    else:
        parts.append("（検出された課題はありません）")

    return "\n".join(parts).strip() + "\n"
