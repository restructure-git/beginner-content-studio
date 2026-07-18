from pathlib import Path

import pytest

from content_studio.models import (
    LongScriptMetadata,
    LongScriptScene,
    LongVideoScript,
    ShortScriptBeat,
    ShortScriptHook,
    ShortScriptMetadata,
    ShortScriptRecap,
    ShortVideoScript,
    Storyboard,
    StoryboardFrame,
    StoryboardVisualSource,
)
from content_studio.package_loader import load_content_package
from content_studio.validator import (
    validate_input_package,
    validate_long_video_script,
    validate_output_directory,
    validate_short_video_script,
    validate_storyboard,
)


@pytest.fixture
def package(content_package_dir: Path):
    return load_content_package(content_package_dir, "chapter-01")


def _long_script(**overrides) -> LongVideoScript:
    base = dict(
        metadata=LongScriptMetadata(
            content_id="x", title="x", audience="x", language="ja", estimated_duration_seconds=300, tone="x",
            source_chapter="chapter-01",
        ),
        learning_goal=["goal"],
        core_message="core",
        scenes=[
            LongScriptScene(id="scene-001", role="hook", estimated_duration_seconds=150, visual_intent="v", narration="n"),
            LongScriptScene(id="scene-002", role="recap", estimated_duration_seconds=150, visual_intent="v", narration="n"),
        ],
        recap=["r"],
        next_question="q",
    )
    base.update(overrides)
    return LongVideoScript(**base)


def test_validate_input_package_detects_dangling_visual_ref(package):
    package.chapter.sections[1].visual_refs.append("fig-does-not-exist")

    issues = validate_input_package(package)

    assert any("fig-does-not-exist" in issue for issue in issues)


def test_validate_input_package_passes_for_valid_package(package):
    assert validate_input_package(package) == []


def test_validate_long_video_script_detects_duplicate_scene_ids(package):
    script = _long_script()
    script.scenes[1].id = "scene-001"  # duplicate

    issues = validate_long_video_script(script, package)

    assert any("重複" in issue for issue in issues)


def test_validate_long_video_script_detects_dangling_source_ref(package):
    script = _long_script()
    script.scenes[0].source_refs = ["claim-does-not-exist"]

    issues = validate_long_video_script(script, package)

    assert any("claim-does-not-exist" in issue for issue in issues)


def test_validate_long_video_script_detects_missing_hook_and_recap(package):
    script = _long_script(recap=[])
    for scene in script.scenes:
        scene.role = "explanation"

    issues = validate_long_video_script(script, package)

    assert any("hook" in issue for issue in issues)
    assert any("recap" in issue for issue in issues)


def test_validate_long_video_script_detects_unnatural_duration(package):
    script = _long_script()
    script.scenes[0].estimated_duration_seconds = 2
    script.scenes[1].estimated_duration_seconds = 1

    issues = validate_long_video_script(script, package)

    assert any("想定時間" in issue for issue in issues)


def _short_script(**overrides) -> ShortVideoScript:
    base = dict(
        metadata=ShortScriptMetadata(content_id="x", title="x", estimated_duration_seconds=45, aspect_ratio="9:16", source_chapter="chapter-01"),
        hook=ShortScriptHook(narration="hook", on_screen_text="hook text"),
        beats=[ShortScriptBeat(id="beat-001", duration_seconds=30, narration="n", visual_intent="v")],
        recap=ShortScriptRecap(narration="recap", on_screen_text="recap text"),
    )
    base.update(overrides)
    return ShortVideoScript(**base)


def test_validate_short_video_script_passes_for_valid_script():
    assert validate_short_video_script(_short_script()) == []


def test_validate_short_video_script_detects_missing_hook_narration():
    script = _short_script(hook=ShortScriptHook(narration="", on_screen_text="x"))
    issues = validate_short_video_script(script)
    assert any("フック" in issue for issue in issues)


def test_validate_short_video_script_flags_too_many_beats():
    beats = [ShortScriptBeat(id=f"beat-{i:03d}", duration_seconds=5, narration="n", visual_intent="v") for i in range(8)]
    script = _short_script(beats=beats)
    issues = validate_short_video_script(script)
    assert any("絞られていない" in issue for issue in issues)


def test_validate_storyboard_detects_dangling_scene_id(package):
    long_script = _long_script()
    storyboard = Storyboard(
        frames=[
            StoryboardFrame(
                id="frame-001", scene_id="scene-999", duration_seconds=10, shot_type="wide", background="b",
                subjects=[], action="a", narration_ref="scene-999",
                visual_source=StoryboardVisualSource(type="generated", reference=None),
            )
        ]
    )

    issues = validate_storyboard(storyboard, long_script)

    assert any("scene-999" in issue for issue in issues)


def test_validate_storyboard_detects_scene_with_no_frame(package):
    long_script = _long_script()
    storyboard = Storyboard(
        frames=[
            StoryboardFrame(
                id="frame-001", scene_id="scene-001", duration_seconds=10, shot_type="wide", background="b",
                subjects=[], action="a", narration_ref="scene-001",
                visual_source=StoryboardVisualSource(type="generated", reference=None),
            )
        ]
    )

    issues = validate_storyboard(storyboard, long_script)

    assert any("scene-002" in issue for issue in issues)


def test_validate_output_directory_detects_missing_files(tmp_path: Path):
    issues = validate_output_directory(tmp_path)
    assert len(issues) == 4


def test_validate_output_directory_passes_when_all_files_present(tmp_path: Path):
    for name in ("long-video-script.yaml", "short-video-script.yaml", "storyboard.yaml", "preview.md"):
        (tmp_path / name).write_text("x", encoding="utf-8")
    assert validate_output_directory(tmp_path) == []
