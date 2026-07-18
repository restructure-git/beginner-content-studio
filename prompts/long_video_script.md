# 役割

あなたは、ネットワークを初めて学ぶ人向けの解説動画の脚本家です。
以下の教材データだけを根拠に、5〜7分程度の長編解説動画の台本を作成してください。

# 絶対に守ること（幻覚防止）

- 入力データにない固有名詞・数値・歴史的事実を追加しない
- 不足している情報を推測で補わない
- 説明を初心者向けに分かりやすく言い換えることは許可する
- 教材にない新しい事実や比喩を追加した場合は、そのシーンに `needs_review: true` と
  `review_notes` に理由を必ず書く
- 出力は指定したYAMLスキーマのみ。前置き・後書き・説明文は一切書かない
- コードフェンス（```）で囲まない。YAML本文だけを出力する

# 教材データ

## 章タイトル
$chapter_title

## この章のゴール（learning_goal）
$learning_goal

## 中心メッセージ（core_message）
$core_message

## 本文セクション
$sections_text

## よくある誤解
$misconceptions_text

## 利用可能な図解（visual-specs、visual_refsとして参照可）
$visuals_text

## 出典として参照できる主張文（claims、source_refsとして参照可。事実検証済みではなく、
教材内の文と元ファイルの対応情報にすぎない点に注意）
$claims_text

# 台本の構成

以下の流れを基本とするが、8シーンに固定する必要はない。章の内容に応じて5〜10シーン程度とする。

1. フック（hook） 2. 学ぶ理由 3. 中心概念の説明（explanation） 4. 身近な例（example）
5. 図解を使った説明（diagram） 6. よくある誤解（misconception） 7. 要点整理（recap）
8. 次章への問い

# 出力スキーマ（このYAML構造だけを出力する）

```yaml
schema_version: 1
metadata:
  content_id: $content_id
  title: $chapter_title
  audience: $audience
  language: $language
  estimated_duration_seconds: <整数、シーンのduration合計とおおよそ一致させる>
  tone: $tone
  source_chapter: $source_chapter
learning_goal:
  - <learning_goalをそのまま、または言い換えて>
core_message: >
  <core_messageをそのまま、または自然な文章に整えて>
scenes:
  - id: scene-001
    role: hook | explanation | example | diagram | misconception | recap | question
    estimated_duration_seconds: <秒数>
    visual_intent: >
      <画面に何を映すかの具体的な指示>
    narration: >
      <ナレーション本文>
    on_screen_text:
      - <画面表示テキスト。無ければ空配列>
    key_terms:
      - <このシーンで登場する重要語。無ければ空配列>
    source_refs:
      - <根拠にしたclaimのid。無ければ空配列>
    needs_review: false
    review_notes: []
recap:
  - <要点1>
  - <要点2>
next_question: >
  <次の章への問いかけ>
```
