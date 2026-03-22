"""Morning News Agent — コアエージェント処理モジュール。

Anthropic APIを使用して各テーマのニュースを収集・要約する。
"""

import json
import time
from datetime import date
from typing import Any

import anthropic
import yaml
from dotenv import load_dotenv

load_dotenv()

# デフォルトトピック（config.yamlが存在しない場合のフォールバック）
DEFAULT_TOPICS = [
    {
        "label": "AIエージェント / LLM",
        "query": "AI agent LLM 最新 2025",
        "enabled": True,
    }
]


def collect_news(topic: dict[str, Any], lang: str) -> list[dict[str, Any]]:
    """指定テーマの最新ニュースをWeb検索で収集・要約する。

    Args:
        topic: テーマ情報（label, query を含む辞書）
        lang: レポート言語コード（例: "ja"）

    Returns:
        ニュース記事の辞書リスト。取得失敗時は空リスト。
    """
    client = anthropic.Anthropic()
    today = date.today().strftime("%Y年%m月%d日")

    prompt = f"""今日の日付: {today}

テーマ: {topic['label']}
検索クエリ: {topic['query']}

上記テーマに関する最新ニュースをWeb検索で調べ、最大2件を以下のJSON形式のみで出力してください。
マークダウン、前置き文、説明文は一切含めないでください。JSONのみを出力してください。

{{
  "news": [
    {{
      "title": "記事タイトル",
      "summary": "2〜3文の要約。何が新しいか・なぜ重要かを含む",
      "source": "メディア名",
      "url": "記事URL（不明な場合は空文字）",
      "published": "公開日（不明な場合は空文字）"
    }}
  ]
}}"""

    max_retries = 3
    delay = 2

    for attempt in range(max_retries + 1):
        try:
            response = client.messages.create(
                model="claude-sonnet-4-5",
                max_tokens=1500,
                tools=[
                    {
                        "type": "web_search_20250305",
                        "name": "web_search",
                    }
                ],
                messages=[{"role": "user", "content": prompt}],
            )

            # type: "text" のブロックのみ抽出
            text_content = ""
            for block in response.content:
                if block.type == "text":
                    text_content += block.text

            if not text_content.strip():
                return []

            # JSON部分を抽出（余分なテキストがある場合に備えて）
            text_content = text_content.strip()
            start = text_content.find("{")
            end = text_content.rfind("}") + 1
            if start == -1 or end == 0:
                return []

            parsed = json.loads(text_content[start:end])
            return parsed.get("news", [])

        except anthropic.RateLimitError:
            if attempt < max_retries:
                print(f"  レート制限エラー。{delay}秒後にリトライ ({attempt + 1}/{max_retries})...")
                time.sleep(delay)
                delay *= 2
            else:
                print(f"  レート制限エラー: 最大リトライ回数を超えました。テーマをスキップします。")
                return []
        except anthropic.APIConnectionError as e:
            raise RuntimeError(f"API接続エラー: {e}") from e
        except json.JSONDecodeError as e:
            print(f"  JSONパースエラー ({topic['label']}): {e}。テーマをスキップします。")
            return []
        except Exception as e:
            print(f"  予期しないエラー ({topic['label']}): {e}。テーマをスキップします。")
            return []

    return []


def run_agent(config_path: str = "config.yaml") -> list[dict[str, Any]]:
    """設定ファイルを読み込み、有効なテーマのニュースを収集する。

    Args:
        config_path: config.yamlのパス

    Returns:
        [{ "topic": label, "items": [...] }, ...] 形式のリスト
    """
    import os

    lang = os.getenv("REPORT_LANG", "ja")

    # config.yaml読み込み（存在しない場合はデフォルトにフォールバック）
    topics = DEFAULT_TOPICS
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
            topics = config.get("topics", DEFAULT_TOPICS)
    except FileNotFoundError:
        print(f"設定ファイル '{config_path}' が見つかりません。デフォルトテーマを使用します。")

    enabled_topics = [t for t in topics if t.get("enabled", True)]

    if not enabled_topics:
        print("有効なテーマがありません。")
        return []

    results = []
    for i, topic in enumerate(enabled_topics):
        print(f"  [{i + 1}/{len(enabled_topics)}] {topic['label']} を処理中...")
        items = collect_news(topic, lang)
        results.append({"topic": topic["label"], "items": items})

        # レート制限対策: テーマ間に待機
        if i < len(enabled_topics) - 1:
            time.sleep(2)

    return results
