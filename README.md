# beginner-content-studio

`deeptutor-network-academy` の `book_agent` が出力する **content-package**
（1章分の構造化データ）を読み込み、初心者向けの**長編動画台本・ショート動画台本・絵コンテ・
人間確認用プレビュー**を生成するプロトタイプ。

## このリポジトリの目的

動画生成システムそのものを完成させることではなく、実際に1章分（`chapter-01`）の台本と
絵コンテを1本作り、**現在の`content-package`に何が足りないか**を発見することが目的。
成功基準はコード量ではなく、「初心者が実際に視聴できそうな台本と絵コンテが1本できるか」。

## deeptutor-network-academyとの関係

このリポジトリは [`deeptutor-network-academy`](https://github.com/restructure-git/deeptutor-network-academy)
とは完全に独立している。

- `deeptutor-network-academy`（`book_agent`）: 教材Markdownから書籍(`book.md`)と
  構造化データ(`content-package/`)を作る
- `beginner-content-studio`（このリポジトリ）: その`content-package`を**読むだけ**で、
  書き換えたり内部へ取り込んだりしない。`--package`で外部パスを指定して読み込む

## content-packageとは何か

`deeptutor-network-academy`の`book_agent`がビルドごとに生成する構造化YAML一式。

```text
content-package/
├─ manifest.yaml       # project/version/generated_at/language/chapters一覧
├─ glossary.yaml       # 用語集
├─ concepts.yaml       # 教材全体の重要概念一覧（このリポジトリでは未使用）
├─ claims.yaml         # 本文解説を文単位に分割した「主張」一覧と出典ファイル
├─ visual-specs.yaml   # 図解の一覧（id/種類/章/キャプション/状態）
└─ chapters/
   └─ chapter-01.yaml  # 章ごとの構造化データ（learning_goal/core_message/sections/summary）
```

**重要**: `claims.yaml`は「教材内の文と元ファイルの対応情報」であり、
**事実検証済みのデータではない**。文単位に機械的に分割しただけで、内容の正しさを
保証するものではない。台本の`source_refs`はあくまで「どの文を参考にしたか」の
追跡情報として扱うこと。

## 必要環境

- Python 3.12以上
- PyYAML（`requirements.txt`）。テストにはpytestも必要（`requirements-dev.txt`）
- 実際に生成する場合のみ [Ollama](https://ollama.com)。テストはMockLLMClientのみで完結し、
  実Ollamaを一切使用しない

## セットアップ（PowerShell）

```powershell
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"

py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -e .
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

## Ollamaの起動方法

```powershell
ollama list
# qwen2.5:14b が無ければ:
ollama serve
ollama pull qwen2.5:14b
```

## CLI使用例

```powershell
# content-packageの検証のみ（生成しない）
.venv\Scripts\python.exe -m content_studio validate `
  --package "D:\path\to\deeptutor-network-academy\outputs\network-beginner\latest\content-package" `
  --chapter chapter-01

# 長編/ショート台本・絵コンテ・previewを生成（実Ollama使用）
.venv\Scripts\python.exe -m content_studio generate `
  --package "D:\path\to\deeptutor-network-academy\outputs\network-beginner\latest\content-package" `
  --chapter chapter-01 `
  --output outputs\network-chapter-01 `
  --model qwen2.5:14b

# 生成済みYAMLからpreview.mdだけを再生成する（LLM呼び出しなし）
.venv\Scripts\python.exe -m content_studio preview --output outputs\network-chapter-01
```

`--package`は外部ディレクトリを直接指すことができ、このリポジトリへコピーする必要はない。

## 出力ファイルの説明

```text
outputs/network-chapter-01/
├─ long-video-script.yaml    # 5〜7分の長編解説動画の台本（schema_version: 1）
├─ short-video-script.yaml   # 30〜60秒のショート動画台本（9:16、1メッセージに集中）
├─ storyboard.yaml           # 長編台本の各シーンに対応する絵コンテ（画像/動画は生成しない）
├─ preview.md                # 上記3つを人間が読みやすい形にまとめたMarkdown
└─ generation-report.json    # 生成結果・警告・検証エラー・content-packageの不足点
```

**現段階では動画のレンダリング（実際の映像・音声ファイルの生成）は一切行わない。**
`storyboard.yaml`は後続のレンダラーや画像生成エージェントへ渡すための「指示データ」。

## Mockを使ったテスト方法

全テストは`MockLLMClient`のみを使い、実Ollamaへは一切接続しない。

```powershell
.venv\Scripts\python.exe -m pytest -q
```

## プロトタイプの制限

- 複数章の一括生成は未対応（`chapter-01`を含む1章ずつの生成のみ）
- `core_message`の独自要約生成は行わない（content-package側の値をそのまま使う）
- `claims.yaml`は事実検証済みではない（前述）
- 動画ファイル生成・FFmpeg/Remotion/Manim/MoviePy連携・音声合成・BGM/画像生成・
  字幕ファイル生成・YouTube/SNS投稿・複数章一括変換・Web UI・MCPサーバー・
  自律型マルチエージェントは今回のスコープ外（詳細はコミット履歴・PR説明を参照）
- `content_package_gaps`は固定のコード上チェックリストであり、LLMによる自己申告ではない

## samples/

実際にOllama(`qwen2.5:14b`)で`chapter-01`を生成した代表サンプルを
[`samples/network-chapter-01/`](samples/network-chapter-01/)に保存している
（ローカル絶対パス・秘密情報は含まない）。
