import json
from pathlib import Path

from content_studio.cli import main

VALID_LONG_YAML = """
schema_version: 1
metadata:
  title: テストタイトル
scenes:
  - id: scene-001
    role: hook
    estimated_duration_seconds: 150
    visual_intent: 画面の指示
    narration: ナレーション本文
    source_refs: [claim-001]
  - id: scene-002
    role: recap
    estimated_duration_seconds: 150
    visual_intent: 別の指示
    narration: 二つ目のナレーション
recap:
  - 要点1
next_question: 次はどうなる？
"""

VALID_SHORT_YAML = """
schema_version: 1
metadata:
  title: ショートタイトル
hook:
  narration: フック文
  on_screen_text: フック表示
beats:
  - id: beat-001
    duration_seconds: 30
    narration: ビート1
    visual_intent: 指示1
recap:
  narration: まとめ文
  on_screen_text: まとめ表示
"""

VALID_STORYBOARD_YAML = """
schema_version: 1
frames:
  - id: frame-001
    scene_id: scene-001
    duration_seconds: 150
    shot_type: wide
    background: 背景
    subjects: [pc]
    action: アクション
    narration_ref: scene-001
    visual_source:
      type: content-package
      reference: fig-ch01-01
  - id: frame-002
    scene_id: scene-002
    duration_seconds: 150
    shot_type: wide
    background: 背景2
    subjects: [server]
    action: アクション2
    narration_ref: scene-002
    visual_source:
      type: generated
      reference: null
"""


def test_cli_validate_succeeds_for_valid_package(content_package_dir: Path, capsys):
    exit_code = main(["validate", "--package", str(content_package_dir), "--chapter", "chapter-01"])
    assert exit_code == 0
    assert "[OK]" in capsys.readouterr().out


def test_cli_validate_fails_for_missing_chapter(content_package_dir: Path, capsys):
    exit_code = main(["validate", "--package", str(content_package_dir), "--chapter", "chapter-99"])
    assert exit_code == 1
    assert "[NG]" in capsys.readouterr().out


def test_cli_generate_with_mock_llm_writes_all_files(content_package_dir: Path, tmp_path: Path, monkeypatch):
    responses = {"long": VALID_LONG_YAML, "short": VALID_SHORT_YAML, "storyboard": VALID_STORYBOARD_YAML}

    def fake_make_llm_client(backend, model, base_url, temperature):
        from content_studio.llm_client import MockLLMClient

        def responder(prompt: str) -> str:
            if "絵コンテ" in prompt:
                return responses["storyboard"]
            if "ショート動画" in prompt:
                return responses["short"]
            return responses["long"]

        return MockLLMClient(responder=responder)

    monkeypatch.setattr("content_studio.cli._make_llm_client", fake_make_llm_client)

    output_dir = tmp_path / "out"
    exit_code = main(
        [
            "generate",
            "--package", str(content_package_dir),
            "--chapter", "chapter-01",
            "--output", str(output_dir),
            "--llm", "mock",
        ]
    )

    assert exit_code == 0
    assert (output_dir / "long-video-script.yaml").exists()
    assert (output_dir / "short-video-script.yaml").exists()
    assert (output_dir / "storyboard.yaml").exists()
    assert (output_dir / "preview.md").exists()
    assert (output_dir / "generation-report.json").exists()

    report = json.loads((output_dir / "generation-report.json").read_text(encoding="utf-8"))
    assert report["status"] == "success"
    assert report["source_chapter"] == "chapter-01"
    assert set(report["generated_files"]) == {
        "long-video-script.yaml", "short-video-script.yaml", "storyboard.yaml", "preview.md",
    }
    assert isinstance(report["content_package_gaps"], list)


def test_cli_generate_fails_cleanly_on_bad_llm_output(content_package_dir: Path, tmp_path: Path, monkeypatch):
    from content_studio.llm_client import MockLLMClient

    monkeypatch.setattr(
        "content_studio.cli._make_llm_client",
        lambda backend, model, base_url, temperature: MockLLMClient(response="not: [valid: yaml: ["),
    )

    output_dir = tmp_path / "out"
    exit_code = main(
        ["generate", "--package", str(content_package_dir), "--chapter", "chapter-01", "--output", str(output_dir), "--llm", "mock"]
    )

    assert exit_code == 1
    assert not (output_dir / "long-video-script.yaml").exists()
    report = json.loads((output_dir / "generation-report.json").read_text(encoding="utf-8"))
    assert report["status"] == "failed"
    assert report["validation_errors"]


def test_cli_preview_regenerates_preview_md(content_package_dir: Path, tmp_path: Path, monkeypatch):
    from content_studio.llm_client import MockLLMClient

    def fake_make_llm_client(backend, model, base_url, temperature):
        def responder(prompt: str) -> str:
            if "絵コンテ" in prompt:
                return VALID_STORYBOARD_YAML
            if "ショート動画" in prompt:
                return VALID_SHORT_YAML
            return VALID_LONG_YAML

        return MockLLMClient(responder=responder)

    monkeypatch.setattr("content_studio.cli._make_llm_client", fake_make_llm_client)

    output_dir = tmp_path / "out"
    main(["generate", "--package", str(content_package_dir), "--chapter", "chapter-01", "--output", str(output_dir), "--llm", "mock"])

    (output_dir / "preview.md").unlink()
    exit_code = main(["preview", "--output", str(output_dir)])

    assert exit_code == 0
    assert (output_dir / "preview.md").exists()
