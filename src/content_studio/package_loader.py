"""Loads a ``content-package`` directory produced by
``deeptutor-network-academy``'s ``book_agent`` for exactly one chapter.

This never copies or writes into the source directory -- ``--package`` can
point anywhere on disk (an external clone of ``deeptutor-network-academy``,
a network share, wherever the caller keeps it). Only the five files listed
in the dev instructions are read.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import yaml

from content_studio.exceptions import PackageLoadError
from content_studio.models import (
    Claim,
    ContentPackage,
    GlossaryTerm,
    PackageChapter,
    PackageManifest,
    VisualSpec,
)

logger = logging.getLogger("content_studio.package_loader")

REQUIRED_FILES = (
    "manifest.yaml",
    "glossary.yaml",
    "claims.yaml",
    "visual-specs.yaml",
)


def _read_yaml(path: Path) -> Any:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise PackageLoadError(f"読み込めません: {path} ({exc})") from exc
    try:
        return yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise PackageLoadError(f"YAMLとして解釈できません: {path} ({exc})") from exc


def check_package_structure(package_dir: Path, chapter_id: str) -> list[str]:
    """Returns a list of human-readable problems; empty means the package is
    structurally usable for ``load_content_package``. Never raises for
    expected problems (missing files, missing chapter) -- only truly
    unreadable/corrupt files that ``_read_yaml`` can't recover from do."""
    issues: list[str] = []
    package_dir = Path(package_dir)

    if not package_dir.is_dir():
        return [f"content-packageディレクトリが見つかりません: {package_dir}"]

    for filename in REQUIRED_FILES:
        path = package_dir / filename
        if not path.exists():
            issues.append(f"必須ファイルがありません: {filename}")
            continue
        try:
            data = _read_yaml(path)
        except PackageLoadError as exc:
            issues.append(str(exc))
            continue
        if data is None:
            issues.append(f"{filename} が空です")

    chapter_path = package_dir / "chapters" / f"{chapter_id}.yaml"
    if not chapter_path.exists():
        issues.append(f"指定された章が見つかりません: chapters/{chapter_id}.yaml")
    else:
        try:
            chapter_data = _read_yaml(chapter_path)
        except PackageLoadError as exc:
            issues.append(str(exc))
            chapter_data = None
        if isinstance(chapter_data, dict):
            for required_key in ("id", "title", "sections"):
                if required_key not in chapter_data:
                    issues.append(f"chapters/{chapter_id}.yaml に必須フィールド '{required_key}' がありません")
        elif chapter_data is not None:
            issues.append(f"chapters/{chapter_id}.yaml の形式が不正です（マッピングではありません）")

    return issues


def load_content_package(package_dir: Path, chapter_id: str) -> ContentPackage:
    """Loads manifest/glossary/claims/visual-specs plus the single requested
    chapter. Raises ``PackageLoadError`` with every problem found (not just
    the first) if ``check_package_structure`` reports anything."""
    package_dir = Path(package_dir)
    issues = check_package_structure(package_dir, chapter_id)
    if issues:
        raise PackageLoadError("content-packageの検証に失敗しました: " + " / ".join(issues))

    manifest_data = _read_yaml(package_dir / "manifest.yaml") or {}
    manifest = PackageManifest.from_dict(manifest_data)

    if chapter_id not in manifest.chapters:
        logger.warning(
            "指定章 '%s' が manifest.yaml の chapters 一覧にありません（続行します）", chapter_id
        )

    glossary_data = _read_yaml(package_dir / "glossary.yaml") or {}
    glossary = [GlossaryTerm.from_dict(t) for t in glossary_data.get("terms", []) or []]

    claims_data = _read_yaml(package_dir / "claims.yaml") or {}
    claims = [Claim.from_dict(c) for c in claims_data.get("claims", []) or []]

    visuals_data = _read_yaml(package_dir / "visual-specs.yaml") or {}
    visuals = [VisualSpec.from_dict(v) for v in visuals_data.get("visuals", []) or []]

    chapter_data = _read_yaml(package_dir / "chapters" / f"{chapter_id}.yaml") or {}
    chapter = PackageChapter.from_dict(chapter_data)

    return ContentPackage(
        manifest=manifest,
        glossary=glossary,
        claims=claims,
        visuals=visuals,
        chapter=chapter,
        source_dir=str(package_dir),
    )
