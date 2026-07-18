"""Shared helper for turning an LLM's raw text response into a parsed
YAML/JSON structure. Used by both ``video_script_generator`` and
``storyboard_generator`` -- kept in one place instead of duplicated so a
fix to fence-stripping or error messages only has to happen once.
"""

from __future__ import annotations

import re
from typing import Any

import yaml

from content_studio.exceptions import LLMOutputError

_FENCE_RE = re.compile(r"^```(?:yaml|yml|json)?\s*\n(.*?)\n?```\s*$", re.DOTALL | re.MULTILINE)


def strip_code_fence(text: str) -> str:
    """Removes a single leading/trailing ```yaml ... ``` (or ```/```json)
    fence if the whole response is wrapped in one. Leaves the text
    untouched if it isn't fenced at all."""
    stripped = text.strip()
    match = _FENCE_RE.match(stripped)
    if match:
        return match.group(1).strip()
    return stripped


def parse_llm_yaml(text: str, *, context: str) -> dict:
    """Strips an optional code fence, then parses as YAML. Raises
    ``LLMOutputError`` (not a bare yaml.YAMLError) with ``context`` in the
    message so the caller's error identifies which generation step failed."""
    cleaned = strip_code_fence(text)
    if not cleaned:
        raise LLMOutputError(f"{context}: LLMの応答が空です")
    try:
        parsed = yaml.safe_load(cleaned)
    except yaml.YAMLError as exc:
        raise LLMOutputError(f"{context}: LLMの応答をYAMLとして解釈できません: {exc}") from exc
    if not isinstance(parsed, dict):
        raise LLMOutputError(f"{context}: LLMの応答がマッピング（辞書）形式ではありません")
    return parsed


def require_keys(data: dict, keys: tuple[str, ...], *, context: str) -> None:
    missing = [k for k in keys if k not in data]
    if missing:
        raise LLMOutputError(f"{context}: 必須フィールドがありません: {', '.join(missing)}")


def as_str_list(value: Any) -> list[str]:
    """Coerces an LLM-provided field into ``list[str]``, tolerating the
    common ways a model diverges from "a list of strings": ``None``
    (field omitted), a bare string (one item), and ``null`` entries mixed
    into an otherwise real list (dropped, not stringified to ``"None"``)."""
    if value is None:
        return []
    if isinstance(value, str):
        return [value] if value.strip() else []
    return [str(v) for v in value if v is not None]
