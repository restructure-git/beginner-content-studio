from pathlib import Path

import pytest

from content_studio.exceptions import LLMOutputError
from content_studio.llm_client import MockLLMClient
from content_studio.package_loader import load_content_package
from content_studio.video_script_generator import generate_long_video_script, generate_short_video_script

VALID_LONG_YAML = """
schema_version: 1
metadata:
  title: テストタイトル
scenes:
  - id: scene-001
    role: hook
    estimated_duration_seconds: 20
    visual_intent: 画面の指示
    narration: ナレーション本文
    on_screen_text: [表示テキスト]
    key_terms: [インターネット]
    source_refs: [claim-001]
  - id: scene-002
    role: explanation
    estimated_duration_seconds: 40
    visual_intent: 別の指示
    narration: 二つ目のナレーション
recap:
  - 要点1
  - 要点2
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
    duration_seconds: 15
    narration: ビート1
    visual_intent: 指示1
recap:
  narration: まとめ文
  on_screen_text: まとめ表示
"""


@pytest.fixture
def package(content_package_dir: Path):
    return load_content_package(content_package_dir, "chapter-01")


def test_generate_long_video_script_with_mock_llm(package):
    llm = MockLLMClient(response=VALID_LONG_YAML)

    script = generate_long_video_script(package, llm)

    assert len(script.scenes) == 2
    assert script.scenes[0].role == "hook"
    assert script.scenes[0].source_refs == ["claim-001"]
    assert script.recap == ["要点1", "要点2"]
    # Authoritative fields are enforced regardless of what the LLM echoed.
    assert script.metadata.content_id == "network-beginner-fixture-chapter-01"
    assert script.metadata.source_chapter == "chapter-01"
    assert script.metadata.language == "ja"


def test_generate_long_video_script_defaults_duration_from_scenes(package):
    llm = MockLLMClient(response=VALID_LONG_YAML)
    script = generate_long_video_script(package, llm)
    assert script.metadata.estimated_duration_seconds == 60  # 20 + 40, no top-level override given


def test_generate_short_video_script_with_mock_llm(package):
    llm = MockLLMClient(response=VALID_SHORT_YAML)

    script = generate_short_video_script(package, llm)

    assert script.hook.narration == "フック文"
    assert len(script.beats) == 1
    assert script.recap.narration == "まとめ文"
    assert script.metadata.content_id == "network-beginner-fixture-chapter-01-short"
    assert script.metadata.source_chapter == "chapter-01"


def test_generate_long_video_script_strips_code_fence(package):
    fenced = f"```yaml\n{VALID_LONG_YAML.strip()}\n```"
    llm = MockLLMClient(response=fenced)

    script = generate_long_video_script(package, llm)

    assert len(script.scenes) == 2


def test_generate_long_video_script_raises_on_malformed_yaml(package):
    llm = MockLLMClient(response="scenes: [this is not: valid: yaml: [")

    with pytest.raises(LLMOutputError):
        generate_long_video_script(package, llm)


def test_generate_long_video_script_raises_when_scenes_missing(package):
    llm = MockLLMClient(response="schema_version: 1\nmetadata:\n  title: x\n")

    with pytest.raises(LLMOutputError):
        generate_long_video_script(package, llm)


def test_generate_short_video_script_raises_when_beats_missing(package):
    llm = MockLLMClient(response="hook:\n  narration: x\n  on_screen_text: y\nrecap:\n  narration: z\n  on_screen_text: w\n")

    with pytest.raises(LLMOutputError):
        generate_short_video_script(package, llm)


def test_generate_long_video_script_passes_prompt_containing_chapter_title(package):
    llm = MockLLMClient(response=VALID_LONG_YAML)
    generate_long_video_script(package, llm)
    assert "インターネットの向こう側" in llm.prompts_seen[0]
