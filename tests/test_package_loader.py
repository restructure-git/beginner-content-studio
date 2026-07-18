from pathlib import Path

import pytest

from content_studio.exceptions import PackageLoadError
from content_studio.package_loader import check_package_structure, load_content_package


def test_load_content_package_reads_a_valid_package(content_package_dir: Path):
    package = load_content_package(content_package_dir, "chapter-01")

    assert package.manifest.project == "network-beginner-fixture"
    assert package.manifest.language == "ja"
    assert package.chapter.id == "chapter-01"
    assert package.chapter.title == "インターネットの向こう側"
    assert len(package.glossary) == 2
    assert len(package.claims) == 2
    assert len(package.visuals) == 1


def test_check_package_structure_detects_missing_required_file(content_package_dir: Path):
    (content_package_dir / "glossary.yaml").unlink()

    issues = check_package_structure(content_package_dir, "chapter-01")

    assert any("glossary.yaml" in issue for issue in issues)


def test_check_package_structure_detects_missing_chapter(content_package_dir: Path):
    issues = check_package_structure(content_package_dir, "chapter-99")

    assert any("chapter-99" in issue for issue in issues)


def test_load_content_package_raises_for_missing_chapter(content_package_dir: Path):
    with pytest.raises(PackageLoadError):
        load_content_package(content_package_dir, "chapter-99")


def test_check_package_structure_detects_invalid_yaml(content_package_dir: Path):
    (content_package_dir / "claims.yaml").write_text("claims: [this is not: valid: yaml: [", encoding="utf-8")

    issues = check_package_structure(content_package_dir, "chapter-01")

    assert any("YAML" in issue for issue in issues)


def test_check_package_structure_detects_missing_required_chapter_field(content_package_dir: Path):
    chapter_path = content_package_dir / "chapters" / "chapter-01.yaml"
    chapter_path.write_text("id: chapter-01\ntitle: タイトルのみ\n", encoding="utf-8")

    issues = check_package_structure(content_package_dir, "chapter-01")

    assert any("sections" in issue for issue in issues)


def test_check_package_structure_reports_missing_package_directory(tmp_path: Path):
    issues = check_package_structure(tmp_path / "does-not-exist", "chapter-01")

    assert len(issues) == 1
    assert "見つかりません" in issues[0]


def test_content_package_chapter_visuals_and_claims_helpers(content_package_dir: Path):
    package = load_content_package(content_package_dir, "chapter-01")

    visuals = package.chapter_visuals()
    assert [v.id for v in visuals] == ["fig-ch01-01"]

    claims = package.chapter_claims()
    assert len(claims) == 2  # both fixture claims' text appear in chapter-01's explanation section
