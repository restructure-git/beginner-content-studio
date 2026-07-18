"""Writes and reads this repo's own four output files.

Writing is a plain ``dataclasses.asdict`` -> YAML/JSON dump (these are
objects we built ourselves, no LLM quirks to defend against). Loading
reuses the same scene/beat/frame parsing helpers ``video_script_generator``
and ``storyboard_generator`` use for LLM responses -- the on-disk shape is
identical to what those modules parse, so ``content_studio generate`` and
``content_studio preview`` (which loads previously-generated YAML back in)
share one code path instead of two.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

import yaml

from content_studio.models import (
    GenerationReport,
    LongScriptMetadata,
    LongVideoScript,
    ShortScriptHook,
    ShortScriptMetadata,
    ShortScriptRecap,
    ShortVideoScript,
    Storyboard,
)
from content_studio.storyboard_generator import _parse_frame
from content_studio.video_script_generator import _parse_beat, _parse_scene


def _dump_yaml(data: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


def write_long_video_script(script: LongVideoScript, path: Path) -> None:
    _dump_yaml(asdict(script), path)


def write_short_video_script(script: ShortVideoScript, path: Path) -> None:
    _dump_yaml(asdict(script), path)


def write_storyboard(storyboard: Storyboard, path: Path) -> None:
    _dump_yaml(asdict(storyboard), path)


def write_generation_report(report: GenerationReport, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(asdict(report), ensure_ascii=False, indent=2), encoding="utf-8")


def _read_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def load_long_video_script(path: Path) -> LongVideoScript:
    data = _read_yaml(path)
    raw_metadata = data.get("metadata") or {}
    metadata = LongScriptMetadata(
        content_id=str(raw_metadata.get("content_id", "")),
        title=str(raw_metadata.get("title", "")),
        audience=str(raw_metadata.get("audience", "")),
        language=str(raw_metadata.get("language", "")),
        estimated_duration_seconds=int(raw_metadata.get("estimated_duration_seconds", 0)),
        tone=str(raw_metadata.get("tone", "")),
        source_chapter=str(raw_metadata.get("source_chapter", "")),
    )
    scenes = [_parse_scene(s, i) for i, s in enumerate(data.get("scenes") or [])]
    return LongVideoScript(
        metadata=metadata,
        learning_goal=list(data.get("learning_goal") or []),
        core_message=str(data.get("core_message", "")),
        scenes=scenes,
        recap=list(data.get("recap") or []),
        next_question=str(data.get("next_question", "")),
        schema_version=int(data.get("schema_version", 1)),
    )


def load_short_video_script(path: Path) -> ShortVideoScript:
    data = _read_yaml(path)
    raw_metadata = data.get("metadata") or {}
    metadata = ShortScriptMetadata(
        content_id=str(raw_metadata.get("content_id", "")),
        title=str(raw_metadata.get("title", "")),
        estimated_duration_seconds=int(raw_metadata.get("estimated_duration_seconds", 0)),
        aspect_ratio=str(raw_metadata.get("aspect_ratio", "9:16")),
        source_chapter=str(raw_metadata.get("source_chapter", "")),
    )
    raw_hook = data.get("hook") or {}
    hook = ShortScriptHook(
        narration=str(raw_hook.get("narration", "")), on_screen_text=str(raw_hook.get("on_screen_text", ""))
    )
    raw_recap = data.get("recap") or {}
    recap = ShortScriptRecap(
        narration=str(raw_recap.get("narration", "")), on_screen_text=str(raw_recap.get("on_screen_text", ""))
    )
    beats = [_parse_beat(b, i) for i, b in enumerate(data.get("beats") or [])]
    return ShortVideoScript(
        metadata=metadata, hook=hook, beats=beats, recap=recap, schema_version=int(data.get("schema_version", 1))
    )


def load_storyboard(path: Path, valid_scene_ids: set[str]) -> Storyboard:
    data = _read_yaml(path)
    frames = [_parse_frame(f, i, valid_scene_ids) for i, f in enumerate(data.get("frames") or [])]
    return Storyboard(
        frames=frames,
        source_script=str(data.get("source_script", "long-video-script.yaml")),
        schema_version=int(data.get("schema_version", 1)),
    )
