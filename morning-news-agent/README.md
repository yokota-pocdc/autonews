# 🌅 Morning News Agent

毎朝、指定テーマの最新ニュースをWeb検索で収集・要約し、Markdown形式のレポートを生成するCLIエージェント。

## セットアップ

### 1. 依存ライブラリのインストール

```bash
pip install -r requirements.txt
```

### 2. 環境変数の設定

`.env.example` をコピーして `.env` を作成し、APIキーを設定します。

```bash
cp .env.example .env
```

`.env` を編集:

```
ANTHROPIC_API_KEY=your_actual_api_key_here
OUTPUT_DIR=./output
REPORT_LANG=ja
```

## 使い方

### 即時実行（テスト用）

```bash
python scheduler.py --now
```

### 定期実行（毎朝7:00）

```bash
python scheduler.py --schedule
```

`Ctrl+C` で安全に停止できます。

## テーマの設定

`config.yaml` でニュース収集テーマを管理します。

```yaml
topics:
  - label: "テーマ名"
    query: "検索クエリ"
    enabled: true   # false にするとスキップ
```

- **テーマの追加**: `topics` リストに新しいエントリを追加する
- **テーマの無効化**: `enabled: false` に設定する

## 出力ファイルの確認

レポートは `output/` ディレクトリに `YYYYMMDD_morning_news.md` 形式で保存されます。

```bash
ls output/
cat output/20250101_morning_news.md
```
