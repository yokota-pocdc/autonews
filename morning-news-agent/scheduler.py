"""Morning News Agent — スケジューラー / エントリポイント。

即時実行モード (--now) と定期実行モード (--schedule) を提供する。

使用例:
    python scheduler.py --now        # 即時実行（テスト用）
    python scheduler.py --schedule   # 毎朝7:00に定期実行
"""

import argparse
import os
import sys
from datetime import datetime

import schedule
import time
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table
from rich import print as rprint

import agent
import reporter

load_dotenv()

console = Console()


def run_now() -> None:
    """ニュース収集・レポート生成・保存を即時実行する。"""
    output_dir = os.getenv("OUTPUT_DIR", "./output")
    lang = os.getenv("REPORT_LANG", "ja")

    console.rule("[bold cyan]🌅 Morning News Agent 開始[/bold cyan]")
    console.print(f"[dim]実行時刻: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}[/dim]")
    console.print()

    # ニュース収集
    console.print("[bold]📡 ニュースを収集中...[/bold]")
    try:
        results = agent.run_agent()
    except RuntimeError as e:
        console.print(f"[bold red]エラー: {e}[/bold red]")
        sys.exit(1)

    if not results:
        console.print("[yellow]有効なテーマがありません。終了します。[/yellow]")
        sys.exit(0)

    # レポート生成・保存
    console.print()
    console.print("[bold]📝 レポートを生成中...[/bold]")
    report_content = reporter.generate_report(results, lang)
    saved_path = reporter.save_report(report_content, output_dir)

    # サマリー表示
    console.print()
    table = Table(title="収集結果サマリー", show_header=True, header_style="bold magenta")
    table.add_column("テーマ", style="cyan", no_wrap=True)
    table.add_column("件数", justify="right", style="green")

    for result in results:
        count = len(result.get("items", []))
        table.add_row(result["topic"], str(count))

    console.print(table)
    console.print()
    console.print(f"[bold green]✅ レポートを保存しました: {saved_path}[/bold green]")
    console.rule()


def run_scheduled() -> None:
    """毎朝7:00に定期実行するスケジューラーを起動する。"""
    console.rule("[bold cyan]🕐 Morning News Agent スケジューラー起動[/bold cyan]")
    console.print("[dim]毎朝 07:00 に自動実行します。Ctrl+C で停止。[/dim]")
    console.print()

    schedule.every().day.at("07:00").do(_scheduled_job)

    try:
        while True:
            schedule.run_pending()
            time.sleep(30)
    except KeyboardInterrupt:
        console.print()
        console.print("[yellow]スケジューラーを停止しました。[/yellow]")


def _scheduled_job() -> None:
    """スケジューラーから呼び出される実行ジョブ。"""
    console.log("[bold cyan]定期実行を開始します...[/bold cyan]")
    try:
        run_now()
        console.log("[bold green]定期実行が完了しました。[/bold green]")
    except SystemExit:
        console.log("[yellow]実行が終了しました（有効なテーマなし）。[/yellow]")
    except Exception as e:
        console.log(f"[bold red]定期実行でエラーが発生しました: {e}[/bold red]")


def main() -> None:
    """CLIエントリポイント。"""
    parser = argparse.ArgumentParser(
        description="Morning News Agent — 毎朝の最新ニュースを収集・レポート生成するCLIエージェント"
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--now", action="store_true", help="即時実行（テスト用）")
    group.add_argument("--schedule", action="store_true", help="毎朝7:00に定期実行")

    args = parser.parse_args()

    if args.now:
        run_now()
    elif args.schedule:
        run_scheduled()


if __name__ == "__main__":
    main()
