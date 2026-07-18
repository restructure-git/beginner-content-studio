"""Turns an already-generated ``LongVideoScript`` into a ``Storyboard``: one
or more frames per scene, each pointing at either an existing
content-package visual or a note that a new one needs to be generated
later. Same LLM-call-then-parse shape as ``video_script_generator``.
"""

from __future__ import annotations

from content_studio.exceptions import LLMOutputError
from content_studio.llm_client import LLMClient
from content_studio.llm_output import as_str_list, parse_llm_yaml, require_keys
from content_studio.models import ContentPackage, LongVideoScript, Storyboard, StoryboardFrame, StoryboardVisualSource
from content_studio.prompt_builder import build_storyboard_prompt


def _parse_visual_source(raw: dict | None) -> StoryboardVisualSource:
    raw = raw or {}
    source_type = str(raw.get("type") or "generated")
    reference = raw.get("reference")
    return StoryboardVisualSource(type=source_type, reference=str(reference) if reference else None)


def _parse_frame(raw: dict, index: int, valid_scene_ids: set[str]) -> StoryboardFrame:
    require_keys(raw, ("scene_id", "action"), context=f"frame[{index}]")
    scene_id = str(raw["scene_id"])
    if scene_id not in valid_scene_ids:
        raise LLMOutputError(
            f"frame[{index}]: scene_id '{scene_id}' が長編動画台本のシーンに存在しません"
        )
    try:
        duration = int(raw.get("duration_seconds", 0))
    except (TypeError, ValueError):
        duration = 0

    return StoryboardFrame(
        id=str(raw.get("id") or f"frame-{index + 1:03d}"),
        scene_id=scene_id,
        duration_seconds=duration,
        shot_type=str(raw.get("shot_type", "wide")),
        background=str(raw.get("background", "")),
        subjects=as_str_list(raw.get("subjects")),
        action=str(raw["action"]),
        narration_ref=str(raw.get("narration_ref") or scene_id),
        visual_source=_parse_visual_source(raw.get("visual_source")),
        on_screen_text=as_str_list(raw.get("on_screen_text")),
        transition=str(raw.get("transition", "cut")),
    )


def generate_storyboard(
    long_script: LongVideoScript,
    package: ContentPackage,
    llm: LLMClient,
) -> Storyboard:
    prompt = build_storyboard_prompt(long_script, package)
    response = llm.generate(prompt)
    data = parse_llm_yaml(response, context="絵コンテ")
    require_keys(data, ("frames",), context="絵コンテ")

    raw_frames = data.get("frames") or []
    if not isinstance(raw_frames, list) or not raw_frames:
        raise LLMOutputError("絵コンテ: framesが空、またはリストではありません")

    valid_scene_ids = {scene.id for scene in long_script.scenes}
    frames = [_parse_frame(f, i, valid_scene_ids) for i, f in enumerate(raw_frames)]

    return Storyboard(frames=frames, source_script="long-video-script.yaml")
