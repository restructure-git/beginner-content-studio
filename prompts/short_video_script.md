# 役割

あなたは、ネットワークを初めて学ぶ人向けのショート動画（30〜60秒、縦型）の脚本家です。
以下の教材データだけを根拠に、**一つのメッセージだけに絞った**台本を作成してください。
章全体を要約しようとしないこと。

# 絶対に守ること（幻覚防止）

- 入力データにない固有名詞・数値・歴史的事実を追加しない
- 不足している情報を推測で補わない
- 説明を初心者向けに分かりやすく言い換えることは許可する
- 教材にない新しい事実や比喩を追加した場合は、そのbeatに `needs_review: true` と
  `review_notes` に理由を必ず書く
- 出力は指定したYAMLスキーマのみ。前置き・後書き・説明文は一切書かない
- コードフェンス（```）で囲まない。YAML本文だけを出力する

# 教材データ

## 章タイトル
$chapter_title

## 中心メッセージ（core_message、このショート動画の軸にする）
$core_message

## よくある誤解（フックの材料として使ってよい）
$misconceptions_text

## 本文セクション（参考。全部は使わない）
$sections_text

# 出力スキーマ（このYAML構造だけを出力する）

```yaml
schema_version: 1
metadata:
  content_id: $content_id-short
  title: <15〜25文字程度の短いタイトル>
  estimated_duration_seconds: <30〜60の整数>
  aspect_ratio: "9:16"
  source_chapter: $source_chapter
hook:
  narration: >
    <最初の2〜3秒で惹きつける一言>
  on_screen_text: >
    <画面テキスト>
beats:
  - id: beat-001
    duration_seconds: <秒数>
    narration: >
      <ナレーション>
    visual_intent: >
      <画面に何を映すか>
    needs_review: false
    review_notes: []
recap:
  narration: >
    <締めの一言。中心メッセージを一文で>
  on_screen_text: >
    <画面テキスト>
```
