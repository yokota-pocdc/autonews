"""Morning News Agent — Markdownレポート生成モジュール。

収集したニュースデータをMarkdown形式のレポートに変換し、ファイルに保存する。
"""

import os
from datetime import date
from typing import Any


def generate_report(results: list[dict[str, Any]], lang: str = "ja") -> str:
    """ニュース収集結果をMarkdown形式のレポートに変換する。

    Args:
        results: run_agent()が返す [{ "topic": str, "items": [...] }] 形式のリスト
        lang: レポート言語コード（現在は将来の拡張用）

    Returns:
        Markdown形式のレポート文字列
    """
    today = date.today().strftime("%Y年%m月%d日")
    lines: list[str] = []

    lines.append("# 🌅 Morning News Report")
    lines.append(f"**{today}**")
    lines.append("")
    lines.append("---")
    lines.append("")

    for result in results:
        topic_label = result.get("topic", "不明なテーマ")
        items = result.get("items", [])

        lines.append(f"## {topic_label}")
        lines.append("")

        if not items:
            lines.append("*このテーマのニュースは取得できませんでした。*")
            lines.append("")
            lines.append("---")
            lines.append("")
            continue

        for idx, item in enumerate(items, start=1):
            title = item.get("title", "タイトル不明")
            summary = item.get("summary", "")
            source = item.get("source", "")
            url = item.get("url", "")
            published = item.get("published", "")

            lines.append(f"### {idx}. {title}")

            if published:
                lines.append(f"*{published}*")
                lines.append("")

            if summary:
                lines.append(f"> {summary}")
                lines.append("")

            meta_parts = []
            if source:
                meta_parts.append(f"📰 {source}")
            if url:
                meta_parts.append(f"🔗 [{url}]({url})")

            if meta_parts:
                lines.append(" | ".join(meta_parts))
                lines.append("")

        lines.append("---")
        lines.append("")

    return "\n".join(lines)


def save_report(content: str, output_dir: str = "./output") -> str:
    """Markdownレポートをファイルに保存する。

    Args:
        content: Markdown形式のレポート文字列
        output_dir: 保存先ディレクトリのパス

    Returns:
        保存したファイルのパス
    """
    os.makedirs(output_dir, exist_ok=True)

    filename = date.today().strftime("%Y%m%d") + "_morning_news.md"
    filepath = os.path.join(output_dir, filename)

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)

    return filepath
