# Morning News Agent — Claude Code 実装指示書

## 概要

毎朝、指定テーマの最新ニュースをWeb検索で収集・要約し、Markdown形式でレポートを生成するCLIエージェント。

---

## 技術スタック

- **言語**: Python 3.11+
- **主要ライブラリ**:
  - `anthropic` (公式SDK)
  - `python-dotenv` (環境変数管理)
  - `schedule` (定期実行)
  - `rich` (ターミナル表示)

---

## ディレクトリ構成

```
morning-news-agent/
├── .env                  # APIキー（Git管理外）
├── .env.example          # サンプル環境変数
├── requirements.txt
├── config.yaml           # テーマ設定ファイル
├── agent.py              # メインエージェント処理
├── scheduler.py          # 定期実行エントリポイント
├── reporter.py           # Markdownレポート生成
├── output/               # 生成レポートの保存先
└── README.md
```

---

## 設定ファイル仕様

### `.env.example`
```
ANTHROPIC_API_KEY=your_api_key_here
OUTPUT_DIR=./output
REPORT_LANG=ja
```

### `config.yaml`
テーマ一覧を管理する。`enabled: false` のテーマはスキップする。

```yaml
topics:
  - label: "測位技術 / GNSS・RTK"
    query: "GNSS RTK 測位技術 最新動向"
    enabled: true

  - label: "屋内測位 / WiFi RTT"
    query: "indoor positioning WiFi RTT 2025"
    enabled: true

  - label: "3D空間インテリジェンス / デジタルツイン"
    query: "3D Gaussian Splatting digital twin spatial intelligence"
    enabled: true

  - label: "秘密計算 / セキュアコンピューティング"
    query: "秘密計算 準同型暗号 セキュアコンピューティング 最新"
    enabled: true

  - label: "AIエージェント / LLM"
    query: "AI agent LLM 最新 2025"
    enabled: true

  - label: "宇宙産業 / JAXA"
    query: "JAXA 宇宙産業 スタートアップ 最新ニュース"
    enabled: false
```

---

## 各モジュールの実装仕様

### `agent.py` — コア処理

**役割**: Anthropic APIを呼び出し、各テーマのニュースを収集・要約する。

**関数: `collect_news(topic: dict, lang: str) -> list[dict]`**

- モデル: `claude-opus-4-5` または `claude-sonnet-4-5`（コスト優先なら後者）
- ツール: `web_search_20250305` を有効化
- `max_tokens`: 1500
- プロンプト設計:
  - 今日の日付を含める
  - テーマラベルと検索クエリを渡す
  - 出力は **JSONのみ** を要求（マークダウン・前置き文禁止）
  - JSON構造:
    ```json
    {
      "news": [
        {
          "title": "記事タイトル",
          "summary": "2〜3文の要約。何が新しいか・なぜ重要かを含む",
          "source": "メディア名",
          "url": "記事URL（不明な場合は空文字）",
          "published": "公開日（不明な場合は空文字）"
        }
      ]
    }
    ```
  - 1テーマあたり最大2件に絞る
- レスポンスの `content` ブロックから `type: "text"` のみ抽出してJSONパース
- JSONパース失敗時は `[]` を返してスキップ（例外で止めない）

**関数: `run_agent(config_path: str) -> list[dict]`**

- `config.yaml` を読み込み `enabled: true` のトピックのみ処理
- 各トピックを順番に `collect_news()` 呼び出し
- レート制限対策: トピック間に `time.sleep(2)` を挟む
- 429エラー発生時: exponential backoff（2秒→4秒→8秒、最大3回リトライ）
- 結果を `[{ "topic": label, "items": [...] }, ...]` の形式で返す

---

### `reporter.py` — レポート生成

**関数: `generate_report(results: list[dict], lang: str) -> str`**

以下のMarkdown形式でレポートを生成する:

```markdown
# 🌅 Morning News Report
**{今日の日付}**

---

## {テーマ名}

### 1. {記事タイトル}
> {要約}

📰 {メディア名} | 🔗 [{URL}]({URL})

---
```

**関数: `save_report(content: str, output_dir: str) -> str`**

- ファイル名: `{YYYYMMDD}_morning_news.md`
- 既存ファイルがある場合は上書き
- 保存先パスを返す

---

### `scheduler.py` — エントリポイント

2つのモードを `argparse` で切り替える:

```
python scheduler.py --now          # 即時実行（テスト用）
python scheduler.py --schedule     # 毎朝7:00に定期実行
```

**`--now` モード**:
1. `agent.run_agent()` を実行
2. `reporter.generate_report()` でMarkdown生成
3. `reporter.save_report()` で `output/` に保存
4. `rich` でターミナルにサマリー表示（テーマ名と件数）

**`--schedule` モード**:
- `schedule` ライブラリで毎朝7:00に `--now` 相当の処理を実行
- 実行ログを標準出力に出力（`rich` のログ形式）
- `Ctrl+C` で安全に停止できること

---

## エラーハンドリング方針

| エラー | 対処 |
|--------|------|
| `429 Too Many Requests` | exponential backoffで最大3回リトライ |
| `JSONDecodeError` | そのテーマをスキップしてログ出力 |
| `APIConnectionError` | エラーメッセージを表示して終了 |
| テーマが0件 | 「有効なテーマがありません」と表示して終了 |

---

## `requirements.txt`

```
anthropic>=0.40.0
python-dotenv>=1.0.0
schedule>=1.2.0
rich>=13.0.0
pyyaml>=6.0.0
```

---

## README.md に含める内容

1. セットアップ手順（`pip install -r requirements.txt`、`.env` 設定）
2. 即時実行コマンド
3. 定期実行コマンド
4. `config.yaml` でのテーマ追加・無効化方法
5. 出力ファイルの確認方法

---

## 実装上の注意事項

- `ANTHROPIC_API_KEY` はコードに直接書かず、必ず `.env` から読み込む
- `output/` ディレクトリが存在しない場合は自動作成する
- `config.yaml` が存在しない場合はデフォルトテーマでフォールバック
- Pythonの型ヒント（`typing`）を全関数に付与する
- 各モジュールに簡潔なdocstringを記載する
