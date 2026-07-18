"""Turns one content-package chapter into a ``LongVideoScript`` and a
``ShortVideoScript`` via the configured ``LLMClient``.

Both functions follow the same shape: build a prompt from the package
(``prompt_builder``), call the LLM, parse its YAML response
(``llm_output``), then construct the dataclass -- overriding the handful of
fields we already know authoritatively (``content_id``, ``source_chapter``,
``language``) rather than trusting whatever the LLM echoed back for them.
That keeps metadata correct even if the model drifts on formatting.
"""

from __future__ import annotations

import logging
from typing import Any

from content_studio.exceptions import LLMOutputError
from content_studio.llm_client import LLMClient
from content_studio.llm_output import as_str_list, parse_llm_yaml, require_keys
from content_studio.models import (
    ContentPackage,
    LongScriptMetadata,
    LongScriptScene,
    LongVideoScript,
    ShortScriptBeat,
    ShortScriptHook,
    ShortScriptMetadata,
    ShortScriptRecap,
    ShortVideoScript,
)
from content_studio.prompt_builder import build_long_video_script_prompt, build_short_video_script_prompt

logger = logging.getLogger("content_studio.video_script_generator")


def _as_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _parse_scene(raw: dict, index: int) -> LongScriptScene:
    require_keys(raw, ("narration",), context=f"scene[{index}]")
    return LongScriptScene(
        id=str(raw.get("id") or f"scene-{index + 1:03d}"),
        role=str(raw.get("role", "explanation")),
        estimated_duration_seconds=_as_int(raw.get("estimated_duration_seconds"), default=20),
        visual_intent=str(raw.get("visual_intent", "")),
        narration=str(raw["narration"]),
        on_screen_text=as_str_list(raw.get("on_screen_text")),
        key_terms=as_str_list(raw.get("key_terms")),
        source_refs=as_str_list(raw.get("source_refs")),
        needs_review=bool(raw.get("needs_review", False)),
        review_notes=as_str_list(raw.get("review_notes")),
    )


def generate_long_video_script(
    package: ContentPackage,
    llm: LLMClient,
    *,
    audience: str = "ネットワークを初めて学ぶ人",
    tone: str = "やさしく、具体的で、落ち着いた説明",
) -> LongVideoScript:
    prompt = build_long_video_script_prompt(package, audience=audience, tone=tone)
    response = llm.generate(prompt)
    data = parse_llm_yaml(response, context="長編動画台本")
    require_keys(data, ("scenes",), context="長編動画台本")

    raw_scenes = data.get("scenes") or []
    if not isinstance(raw_scenes, list) or not raw_scenes:
        raise LLMOutputError("長編動画台本: scenesが空、またはリストではありません")
    scenes = [_parse_scene(s, i) for i, s in enumerate(raw_scenes)]

    raw_metadata = data.get("metadata") or {}
    content_id = f"{package.manifest.project}-{package.chapter.id}"
    metadata = LongScriptMetadata(
        content_id=content_id,  # authoritative -- not taken from the LLM
        title=str(raw_metadata.get("title") or package.chapter.title),
        audience=str(raw_metadata.get("audience") or audience),
        language=package.manifest.language or "ja",  # authoritative
        estimated_duration_seconds=_as_int(
            raw_metadata.get("estimated_duration_seconds"),
            default=sum(s.estimated_duration_seconds for s in scenes),
        ),
        tone=str(raw_metadata.get("tone") or tone),
        source_chapter=package.chapter.id,  # authoritative
    )

    return LongVideoScript(
        metadata=metadata,
        learning_goal=as_str_list(data.get("learning_goal")) or list(package.chapter.learning_goal),
        core_message=str(data.get("core_message") or package.chapter.core_message),
        scenes=scenes,
        recap=as_str_list(data.get("recap")),
        next_question=str(data.get("next_question", "")),
    )


def _parse_beat(raw: dict, index: int) -> ShortScriptBeat:
    require_keys(raw, ("narration",), context=f"beat[{index}]")
    return ShortScriptBeat(
        id=str(raw.get("id") or f"beat-{index + 1:03d}"),
        duration_seconds=_as_int(raw.get("duration_seconds"), default=10),
        narration=str(raw["narration"]),
        visual_intent=str(raw.get("visual_intent", "")),
        needs_review=bool(raw.get("needs_review", False)),
        review_notes=as_str_list(raw.get("review_notes")),
    )


def generate_short_video_script(package: ContentPackage, llm: LLMClient) -> ShortVideoScript:
    prompt = build_short_video_script_prompt(package)
    response = llm.generate(prompt)
    data = parse_llm_yaml(response, context="ショート動画台本")
    require_keys(data, ("hook", "beats", "recap"), context="ショート動画台本")

    raw_beats = data.get("beats") or []
    if not isinstance(raw_beats, list) or not raw_beats:
        raise LLMOutputError("ショート動画台本: beatsが空、またはリストではありません")
    beats = [_parse_beat(b, i) for i, b in enumerate(raw_beats)]

    raw_metadata = data.get("metadata") or {}
    content_id = f"{package.manifest.project}-{package.chapter.id}-short"
    metadata = ShortScriptMetadata(
        content_id=content_id,  # authoritative
        title=str(raw_metadata.get("title") or package.chapter.title),
        estimated_duration_seconds=_as_int(
            raw_metadata.get("estimated_duration_seconds"),
            default=sum(b.duration_seconds for b in beats),
        ),
        aspect_ratio=str(raw_metadata.get("aspect_ratio") or "9:16"),
        source_chapter=package.chapter.id,  # authoritative
    )

    raw_hook = data.get("hook") or {}
    hook = ShortScriptHook(
        narration=str(raw_hook.get("narration", "")),
        on_screen_text=str(raw_hook.get("on_screen_text", "")),
    )

    raw_recap = data.get("recap") or {}
    recap = ShortScriptRecap(
        narration=str(raw_recap.get("narration", "")),
        on_screen_text=str(raw_recap.get("on_screen_text", "")),
    )

    return ShortVideoScript(metadata=metadata, hook=hook, beats=beats, recap=recap)
