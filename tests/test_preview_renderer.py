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
from content_studio.preview_renderer import render_preview


def _sample_long_script() -> LongVideoScript:
    return LongVideoScript(
        metadata=LongScriptMetadata(
            content_id="network-beginner-chapter-01",
            title="インターネットの向こう側",
            audience="ネットワークを初めて学ぶ人",
            language="ja",
            estimated_duration_seconds=300,
            tone="やさしく、具体的で、落ち着いた説明",
            source_chapter="chapter-01",
        ),
        learning_goal=["インターネットの実体を説明できる"],
        core_message="通信相手がどこかにいることを理解する",
        scenes=[
            LongScriptScene(
                id="scene-001", role="hook", estimated_duration_seconds=25, visual_intent="スマホの画面を見せる",
                narration="そのニュースはどこにあるのでしょうか？", on_screen_text=["インターネットとは何か"],
                key_terms=["インターネット"], source_refs=["claim-001"],
            ),
        ],
        recap=["インターネットは複数のネットワークの集合体である"],
        next_question="では、情報はどの道を通って届くのでしょうか。",
    )


def _sample_short_script() -> ShortVideoScript:
    return ShortVideoScript(
        metadata=ShortScriptMetadata(
            content_id="network-beginner-chapter-01-short", title="巨大な1台ではない", estimated_duration_seconds=45,
            aspect_ratio="9:16", source_chapter="chapter-01",
        ),
        hook=ShortScriptHook(narration="インターネットは1台のコンピューターではありません。", on_screen_text="巨大な1台？"),
        beats=[
            ShortScriptBeat(id="beat-001", duration_seconds=15, narration="複数のネットワークがつながっています。", visual_intent="ネットワーク同士をつなぐ図"),
        ],
        recap=ShortScriptRecap(narration="ネットワークのネットワークです。", on_screen_text="Network of Networks"),
    )


def _sample_storyboard() -> Storyboard:
    return Storyboard(
        frames=[
            StoryboardFrame(
                id="frame-001", scene_id="scene-001", duration_seconds=25, shot_type="close-up",
                background="暗い背景にスマートフォン画面", subjects=["smartphone"], action="再生ボタンを押す",
                narration_ref="scene-001", on_screen_text=["この動画はどこから届く？"],
                visual_source=StoryboardVisualSource(type="generated", reference=None), transition="fade",
            ),
        ]
    )


def test_render_preview_includes_all_required_sections():
    md = render_preview(_sample_long_script(), _sample_short_script(), _sample_storyboard(), issues=[])

    assert "# インターネットの向こう側" in md
    assert "## 学習目標" in md
    assert "## 中心メッセージ" in md
    assert "## 長編動画" in md
    assert "## ショート動画" in md
    assert "## 絵コンテ" in md
    assert "## 検出された課題" in md
    assert "scene-001" in md
    assert "claim-001" in md


def test_render_preview_lists_detected_issues():
    md = render_preview(_sample_long_script(), _sample_short_script(), _sample_storyboard(), issues=["問題A", "問題B"])
    assert "問題A" in md
    assert "問題B" in md


def test_render_preview_shows_placeholder_when_no_issues():
    md = render_preview(_sample_long_script(), _sample_short_script(), _sample_storyboard(), issues=[])
    assert "検出された課題はありません" in md


def test_render_preview_preserves_japanese_text_without_mojibake(tmp_path):
    md = render_preview(_sample_long_script(), _sample_short_script(), _sample_storyboard(), issues=[])
    path = tmp_path / "preview.md"
    path.write_text(md, encoding="utf-8")
    reread = path.read_text(encoding="utf-8")
    assert "インターネットの向こう側" in reread
    assert "スマートフォン画面" in reread
