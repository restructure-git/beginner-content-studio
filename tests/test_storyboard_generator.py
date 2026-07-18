from pathlib import Path

import pytest

from content_studio.exceptions import LLMOutputError
from content_studio.llm_client import MockLLMClient
from content_studio.models import (
    LongScriptMetadata,
    LongScriptScene,
    LongVideoScript,
)
from content_studio.package_loader import load_content_package
from content_studio.storyboard_generator import generate_storyboard

VALID_STORYBOARD_YAML = """
schema_version: 1
source_script: long-video-script.yaml
frames:
  - id: frame-001
    scene_id: scene-001
    duration_seconds: 20
    shot_type: wide
    background: 背景の説明
    subjects: [pc, router]
    action: PCからルーターへ矢印が伸びる
    narration_ref: scene-001
    on_screen_text: [表示]
    visual_source:
      type: content-package
      reference: fig-ch01-01
    transition: fade
  - id: frame-002
    scene_id: scene-002
    duration_seconds: 40
    shot_type: close-up
    background: 白背景
    subjects: [server]
    action: サーバーがハイライトされる
    narration_ref: scene-002
    visual_source:
      type: generated
      reference: null
    transition: cut
"""


@pytest.fixture
def package(content_package_dir: Path):
    return load_content_package(content_package_dir, "chapter-01")


@pytest.fixture
def long_script() -> LongVideoScript:
    return LongVideoScript(
        metadata=LongScriptMetadata(
            content_id="x", title="x", audience="x", language="ja", estimated_duration_seconds=60, tone="x",
            source_chapter="chapter-01",
        ),
        learning_goal=["goal"],
        core_message="core",
        scenes=[
            LongScriptScene(id="scene-001", role="hook", estimated_duration_seconds=20, visual_intent="v", narration="n"),
            LongScriptScene(id="scene-002", role="explanation", estimated_duration_seconds=40, visual_intent="v2", narration="n2"),
        ],
        recap=["r"],
        next_question="q",
    )


def test_generate_storyboard_with_mock_llm(package, long_script):
    llm = MockLLMClient(response=VALID_STORYBOARD_YAML)

    storyboard = generate_storyboard(long_script, package, llm)

    assert len(storyboard.frames) == 2
    assert storyboard.frames[0].scene_id == "scene-001"
    assert storyboard.frames[0].visual_source.type == "content-package"
    assert storyboard.frames[0].visual_source.reference == "fig-ch01-01"
    assert storyboard.frames[1].visual_source.reference is None


def test_generate_storyboard_strips_code_fence(package, long_script):
    fenced = f"```yaml\n{VALID_STORYBOARD_YAML.strip()}\n```"
    llm = MockLLMClient(response=fenced)

    storyboard = generate_storyboard(long_script, package, llm)

    assert len(storyboard.frames) == 2


def test_generate_storyboard_raises_on_unknown_scene_id(package, long_script):
    bad_yaml = VALID_STORYBOARD_YAML.replace("scene_id: scene-001", "scene_id: scene-999")
    llm = MockLLMClient(response=bad_yaml)

    with pytest.raises(LLMOutputError):
        generate_storyboard(long_script, package, llm)


def test_generate_storyboard_raises_when_frames_missing(package, long_script):
    llm = MockLLMClient(response="schema_version: 1\nsource_script: x\n")

    with pytest.raises(LLMOutputError):
        generate_storyboard(long_script, package, llm)


def test_generate_storyboard_raises_on_malformed_yaml(package, long_script):
    llm = MockLLMClient(response="frames: [not: valid: yaml: [")

    with pytest.raises(LLMOutputError):
        generate_storyboard(long_script, package, llm)
