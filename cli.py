"""
コマンドラインインターフェース
"""

import argparse
import sys
from pathlib import Path
from typing import Optional

# 相対インポートを試すが、失敗した場合は絶対インポートを使用
try:
    from .core.scanner import Forecaster
except ImportError:
    try:
        from core.scanner import Forecaster
    except ImportError:
        print("Error: Could not import Forecaster. Make sure the package is installed correctly.")
        sys.exit(1)


def main():
    """メインCLI関数"""
    parser = argparse.ArgumentParser(
        description="ErrorForecaster - コード内の潜在的なバグ発生確率を予測",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用例:
  %(prog)s scan module.py
  %(prog)s scan module.py --json
  %(prog)s scan module.py --html report.html
  %(prog)s scan ./src --threshold 70
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='利用可能なコマンド')
    
    # scan コマンド
    scan_parser = subparsers.add_parser('scan', help='ファイルまたはディレクトリをスキャン')
    scan_parser.add_argument('path', help='スキャン対象のファイルまたはディレクトリパス')
    scan_parser.add_argument('--json', action='store_true', help='JSON形式で出力')
    scan_parser.add_argument('--html', metavar='FILE', help='HTMLレポートを出力')
    scan_parser.add_argument('--markdown', metavar='FILE', help='Markdownレポートを出力')
    scan_parser.add_argument('--threshold', type=float, default=0, 
                           help='確率のしきい値（この値以上の確率のみ表示）')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    try:
        if args.command == 'scan':
            run_scan(args)
    except Exception as e:
        print(f"エラー: {e}", file=sys.stderr)
        sys.exit(1)


def run_scan(args):
    """スキャンコマンドを実行"""
    path = args.path
    
    # パスの存在確認
    if not Path(path).exists():
        print(f"エラー: パスが見つかりません: {path}", file=sys.stderr)
        sys.exit(1)
    
    # ファイルかディレクトリかを判定
    if Path(path).is_file():
        results = scan_file(path)
        display_results({path: results}, args)
    elif Path(path).is_dir():
        results = scan_directory(path)
        display_results(results, args)
    else:
        print(f"エラー: 無効なパスです: {path}", file=sys.stderr)
        sys.exit(1)


def scan_file(file_path: str) -> list:
    """単一ファイルをスキャン"""
    print(f"Scanning {file_path}...")
    return Forecaster.scan(file_path)


def scan_directory(dir_path: str) -> dict:
    """ディレクトリをスキャン"""
    print(f"Scanning directory {dir_path}...")
    return Forecaster.scan_dir(dir_path)


def display_results(results: dict, args):
    """結果を表示"""
    # しきい値フィルタリング
    if args.threshold > 0:
        filtered_results = {}
        for file_path, issues in results.items():
            filtered_issues = [
                issue for issue in issues 
                if issue.get('probability', 0) >= args.threshold
            ]
            if filtered_issues:
                filtered_results[file_path] = filtered_issues
        results = filtered_results
    
    # 出力形式の選択
    if args.json:
        print(Forecaster.to_json(results))
    elif args.html:
        Forecaster.export_report(results, args.html, "html")
        print(f"HTMLレポートを出力しました: {args.html}")
    elif args.markdown:
        Forecaster.export_report(results, args.markdown, "markdown")
        print(f"Markdownレポートを出力しました: {args.markdown}")
    else:
        display_text_results(results)


def display_text_results(results: dict):
    """テキスト形式で結果を表示"""
    if not results:
        print("問題は見つかりませんでした。")
        return
    
    total_issues = sum(len(issues) for issues in results.values())
    print(f"\n{total_issues}個の問題が見つかりました:\n")
    
    for file_path, issues in results.items():
        print(f"📁 {file_path}")
        
        if not issues:
            print("  ✅ 問題なし")
        else:
            for issue in issues:
                severity = issue.get('severity', 'MEDIUM')
                probability = issue.get('probability', 0)
                line = issue.get('line', 0)
                pattern = issue.get('pattern', 'Unknown')
                suggestion = issue.get('suggestion', '')
                snippet = issue.get('snippet', '')
                
                # 重要度に応じたアイコン
                severity_icon = {
                    'HIGH': '🔴',
                    'MEDIUM': '🟡', 
                    'LOW': '🟢'
                }.get(severity, '⚪')
                
                print(f"  {severity_icon} [{severity}] line {line}: {pattern}")
                print(f"     → Probability: {probability:.1f}%")
                print(f"     → Suggestion: {suggestion}")
                if snippet:
                    print(f"     → Code: {snippet}")
                print()
        
        print()


if __name__ == '__main__':
    main() 