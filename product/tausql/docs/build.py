#!/usr/bin/env python3
"""Static multi-page documentation generator for TauSQL (EN & JA).

Reads section HTML partials from product/tausql/docs/src/{en,ja}/ and outputs:
  - 13 English HTML pages at product/tausql/docs/[<slug>/]index.html
  - 13 Japanese HTML pages at product/tausql/docs/ja/[<slug>/]index.html
  - Cross-page search indexes + legacy hash anchor maps at:
      product/tausql/docs/assets/docs-search-en.js
      product/tausql/docs/assets/docs-search-ja.js

Zero external dependencies (Python 3 stdlib only).
"""

from __future__ import annotations

import hashlib
import html
import json
import pathlib
import re
from functools import cache
from html.parser import HTMLParser
from typing import Any

DOCS_DIR = pathlib.Path(__file__).resolve().parent
SRC_DIR = DOCS_DIR / "src"
ASSETS_DIR = DOCS_DIR / "assets"

SITE_ORIGIN = "https://tauleap.com"
DOCS_BASE_URL = f"{SITE_ORIGIN}/product/tausql/docs"
UPDATED_DATE = "2026-12-04"
VERSION_EN = "v1.0.5 · Updated 2026-12-04"
VERSION_JA = "v1.0.5 · 更新 2026-12-04"

GROUPS = [
    {"id": "getting-started", "en": "Getting Started", "ja": "はじめに"},
    {"id": "data-import", "en": "Data Import", "ja": "データインポート"},
    {"id": "sql-results", "en": "SQL & Results", "ja": "SQL・結果・書き出し"},
    {"id": "data-sources", "en": "Data Sources", "ja": "テーブル・外部接続"},
    {"id": "architecture-plans", "en": "Architecture & Plans", "ja": "設計・料金・FAQ"},
]

PAGES: list[dict[str, Any]] = [
    {
        "slug": "",
        "group": "getting-started",
        "is_overview": True,
        "sections": ["overview"],
        "en": {
            "nav": "Overview",
            "title": "TauSQL Documentation — Local-First DuckDB SQL Desktop App",
            "h1": "TauSQL Documentation",
            "description": "Official documentation for TauSQL: offline import of CSV, TSV, Parquet, JSON, and Excel into local DuckDB 2.0, Query/Structure/File/QueryHistory views, Table/Stats (SUMMARIZE)/Chart results, local Quack server for Python/Jupyter/AI agents, built-in DuckDB UI, remote Quack / DuckLake, S3/GCS, and Core vs Pro.",
            "lead": "",
        },
        "ja": {
            "nav": "概要",
            "title": "TauSQL ドキュメント — ローカル完結 DuckDB SQL デスクトップアプリ",
            "h1": "TauSQL ドキュメント",
            "description": "TauSQL 公式ドキュメント。CSV・TSV・Parquet・JSON・Excel のオフライン取り込み、Query / Structure / File / QueryHistory ビュー、表・統計（SUMMARIZE）・グラフ表示、ローカル Quack サーバー（Python / Jupyter / AI エージェント接続）、内蔵 DuckDB UI、S3/GCS、Core と Pro の違いを網羅解説します。",
            "lead": "",
        },
    },
    {
        "slug": "getting-started",
        "group": "getting-started",
        "sections": ["install", "quickstart", "settings"],
        "en": {
            "nav": "Install & Quick Start",
            "title": "Install, Quick Start & Settings — TauSQL Documentation",
            "h1": "Install, Quick Start & Settings",
            "description": "System requirements, macOS DMG and Windows EXE/MSI installation, in-app updates, first-minute quick start guide, and language, theme, and display row settings in TauSQL.",
            "lead": "Check system requirements, install TauSQL on macOS or Windows, run your first query in under a minute, and customize language, theme, and display row limits.",
        },
        "ja": {
            "nav": "インストール・クイックスタート",
            "title": "インストール・クイックスタート・設定 — TauSQL ドキュメント",
            "h1": "インストール・クイックスタート・設定",
            "description": "TauSQL の対応 OS、macOS・Windows でのインストールとアプリ内アップデート、初回 1 分のクイックスタート、言語・テーマ・表示上限の設定方法を解説します。",
            "lead": "対応 OS（macOS / Windows）の確認からインストール、最初のデータ取り込み・SQL 実行までの流れと、言語・外観・表示行数の設定をまとめています。",
        },
    },
    {
        "slug": "tutorial",
        "group": "getting-started",
        "sections": [
            "tutorial-step1-import",
            "tutorial-step2-query-history",
            "tutorial-step3-export",
            "tutorial-step4-remote-quack",
            "tutorial-step5-duckdb-ui",
            "tutorial-step6-python-cli",
            "tutorial-step7-ai-agents",
        ],
        "en": {
            "nav": "Data Analysis Tutorial",
            "title": "Taxi Data Analysis Tutorial — TauSQL Documentation",
            "h1": "Taxi Data Analysis Tutorial",
            "description": "End-to-end TauSQL tutorial with downloadable NYC Yellow Taxi sample data (CSV, TSV, Parquet, JSON, Excel): import files, run & re-run queries from QueryHistory, export results, copy remote Quack tables to local DuckDB, chart in DuckDB UI, and connect from Python, DuckDB CLI, Claude Code, and Codex.",
            "lead": "Walk through a complete local-first analytics workflow using a lightweight 100-row NYC Yellow Taxi dataset across all five supported formats—from import and QueryHistory reuse to exports, remote Quack ingestion, DuckDB UI charts, Python/CLI scripts, and AI agents.",
        },
        "ja": {
            "nav": "データ分析チュートリアル",
            "title": "Taxi データで学ぶ実践チュートリアル — TauSQL ドキュメント",
            "h1": "Taxi データで学ぶ実践チュートリアル",
            "description": "ダウンロード可能な NYC Yellow Taxi サンプルデータ（CSV / TSV / Parquet / JSON / Excel）を使った TauSQL 実践チュートリアル。取り込み、SQL 実行と QueryHistory からの再実行、エクスポート、リモート Quack 取り込み、DuckDB UI での分析・グラフ描画、Python / DuckDB CLI・AI エージェント接続まで解説します。",
            "lead": "軽量な 100 行の NYC Yellow Taxi サンプルデータ（全 5 フォーマット対応）を題材に、データの取り込みから SQL 分析・履歴再利用、ファイル書き出し、リモート Quack 取り込み、DuckDB UI での可視化、Python / DuckDB CLI、AI エージェント連携までを一気通貫で体験できます。",
        },
    },
    {
        "slug": "data-import",
        "group": "data-import",
        "sections": ["formats", "import-preview", "bulk-merge"],
        "en": {
            "nav": "File Import & Formats",
            "title": "File Import, Formats & Bulk Merge — TauSQL Documentation",
            "h1": "File Import & Formats",
            "description": "Import CSV (with Shift_JIS auto UTF-8 conversion), TSV, Parquet, JSON/NDJSON, offline Excel, and .gz files with preview, column type overrides, append, and bulk merge.",
            "lead": "Import CSV, TSV, Parquet, JSON, and offline Excel files with automatic Shift_JIS detection, preview, column type overrides, append, and Pro bulk merge.",
        },
        "ja": {
            "nav": "ファイル形式・インポート",
            "title": "対応ファイル形式・プレビュー・大量取り込み — TauSQL ドキュメント",
            "h1": "ファイル形式・インポート",
            "description": "CSV・TSV・Parquet・JSON/NDJSON・オフライン Excel・.gz の取り込み、プレビュー・列型上書き・追記、大量マージ取り込みを解説します。",
            "lead": "CSV / TSV・Parquet・JSON・Excel の対応仕様、プレビューでの列型変更や追記、Pro の大量マージ取り込みを解説します。",
        },
    },
    {
        "slug": "url-cli",
        "group": "data-import",
        "sections": ["url-import", "cli-import"],
        "en": {
            "nav": "URL & CLI Import",
            "title": "HTTP(S) URL & CLI Import — TauSQL Documentation",
            "h1": "URL & CLI Import",
            "description": "Import remote CSV, TSV, Parquet, JSON, or Excel files directly from HTTP(S) URLs, or automate imports and launch .sql files from the terminal via tausql import.",
            "lead": "Pull datasets directly from HTTP(S) URLs or integrate TauSQL into shell scripts and terminal workflows with the tausql CLI.",
        },
        "ja": {
            "nav": "URL・CLI 取り込み",
            "title": "HTTP(S) URL・CLI インポート — TauSQL ドキュメント",
            "h1": "URL・CLI 取り込み",
            "description": "HTTP(S) URL からの直接取り込みと、ターミナルからテーブル作成・追記・.sql 起動ができる tausql import CLI の使い方を解説します。",
            "lead": "公開 HTTP(S) URL からの直接取り込みや、ターミナル・シェルスクリプトから使える tausql import CLI のオプションを解説します。",
        },
    },
    {
        "slug": "sql-analysis",
        "group": "sql-results",
        "sections": ["sql-editor", "sql-files", "sql-history", "explain-profile"],
        "en": {
            "nav": "SQL Editor & Analysis",
            "title": "SQL Editor, .sql Files, History & EXPLAIN — TauSQL Documentation",
            "h1": "SQL Editor & Analysis",
            "description": "Write and execute DuckDB SQL with schema autocomplete, multi-statement result tabs, SQL formatting, .sql file editing, unlimited history & favorites, EXPLAIN plans, and Stats (SUMMARIZE) profiling.",
            "lead": "Explore the DuckDB 2.0 SQL editor, formatter, .sql file workflows, searchable history & favorites, EXPLAIN plans, and Stats (SUMMARIZE) column profiling.",
        },
        "ja": {
            "nav": "SQL エディタ・分析",
            "title": "SQL エディタ・整形・履歴・EXPLAIN・SUMMARIZE — TauSQL ドキュメント",
            "h1": "SQL エディタ・分析",
            "description": "スキーマ補完付き SQL エディタ、複数文のタブ表示、SQL 整形・.sql ファイル編集、無制限の SQL 履歴とお気に入り、EXPLAIN 実行計画、SUMMARIZE プロフィールを解説します。",
            "lead": "DuckDB 2.0 での SQL 実行・複数文タブ・整形・.sql ファイル編集、無制限の履歴とお気に入り、EXPLAIN と SUMMARIZE による分析機能を解説します。",
        },
    },
    {
        "slug": "results-export",
        "group": "sql-results",
        "sections": ["results-grid", "filter-charts", "export-file", "export-table"],
        "en": {
            "nav": "Results, Charts & Export",
            "title": "Result Grid, Charts & Export — TauSQL Documentation",
            "h1": "Results, Charts & Export",
            "description": "Browse large result sets in a virtualized grid, copy as TSV or GFM Markdown, filter/sort columns, plot SVG Bar/Line charts, export to CSV/TSV/Excel/Parquet/JSON, or save results to a table.",
            "lead": "Navigate large result grids, copy TSV or Markdown tables, filter and plot quick SVG charts, and export query output to files or local tables.",
        },
        "ja": {
            "nav": "結果閲覧・グラフ・書き出し",
            "title": "結果グリッド・フィルタ・グラフ・エクスポート — TauSQL ドキュメント",
            "h1": "結果閲覧・グラフ・書き出し",
            "description": "仮想スクロール結果グリッド、TSV / Markdown コピー、列フィルタ・ソート、SVG 簡易チャート、CSV / TSV / Excel / Parquet / JSON 書き出し、別テーブル保存を解説します。",
            "lead": "高速な結果グリッド閲覧とコピー、列フィルタ・ソート・簡易チャート、ファイル書き出し（CSV / TSV / Excel / Parquet / JSON）や別テーブル保存を解説します。",
        },
    },
    {
        "slug": "tables-duckdb",
        "group": "data-sources",
        "sections": ["table-management", "duckdb-files"],
        "en": {
            "nav": "Tables & .duckdb Files",
            "title": "Table Management & External .duckdb Files — TauSQL Documentation",
            "h1": "Tables & External .duckdb Files",
            "description": "Inspect DESCRIBE schemas (column_name, column_type, null, key, default, extra), rename and delete tables, browse File and QueryHistory views, change column types with ALTER COLUMN TYPE / TRY_CAST, and attach external .duckdb database files.",
            "lead": "Inspect table structures, file import history, and SQL history across local and attached databases, change column types, or attach external .duckdb files.",
        },
        "ja": {
            "nav": "テーブル管理・外部 .duckdb",
            "title": "テーブル管理・型変更・外部 .duckdb ファイル — TauSQL ドキュメント",
            "h1": "テーブル管理・外部 .duckdb",
            "description": "テーブルのスキーマ（column_name・column_type・null・key・default・extra）確認・リネーム・削除・カラム型変更、File（ファイル履歴）・QueryHistory（SQL履歴）ビュー、および外部 .duckdb ファイルの接続と参照方法を解説します。",
            "lead": "内蔵・外部 DuckDB や Quack テーブルの構造・ファイル履歴・SQL履歴の確認、カラム型変更、外部 .duckdb ファイルの接続・横断クエリ方法を解説します。",
        },
    },
    {
        "slug": "quack-cloud",
        "group": "data-sources",
        "sections": ["quack-local", "quack-ai-agents", "duckdb-ui", "quack-remote", "cloud-storage"],
        "en": {
            "nav": "Quack, DuckDB UI & Cloud",
            "title": "Local & Remote Quack, DuckDB UI, DuckLake & S3 / GCS — TauSQL Documentation",
            "h1": "Quack, DuckDB UI, DuckLake & S3 / GCS",
            "description": "Expose your local TauSQL database to Python, Jupyter, DuckDB CLI, and Claude Code / Codex via the built-in Local Quack server, launch built-in DuckDB UI in your browser (http://localhost:4213), connect to remote Quack / DuckLake, and query S3 or GCS buckets.",
            "lead": "Connect Python, Jupyter, DuckDB CLI, and AI coding agents (Claude Code & Codex) via localhost Quack, launch built-in DuckDB UI in your browser, query remote Quack / DuckLake servers, or read directly from S3 and GCS.",
        },
        "ja": {
            "nav": "Quack・DuckDB UI・S3 / GCS",
            "title": "ローカル＆リモート Quack・DuckDB UI・DuckLake・S3 / GCS 連携 — TauSQL ドキュメント",
            "h1": "Quack・DuckDB UI・DuckLake・S3 / GCS",
            "description": "Python / Jupyter / CLI や Claude Code・Codex から接続できるローカル Quack サーバー、ブラウザで使える内蔵 DuckDB UI（http://localhost:4213）、リモート Quack / DuckLake 接続、S3 / GCS クラウドストレージ連携を解説します。",
            "lead": "ローカル Quack サーバーによる Python / Jupyter / CLI・Claude Code / Codex 連携、ステータスバーから起動できる DuckDB UI、リモート Quack / DuckLake 接続、S3 / GCS からの直接クエリと取り込みを解説します。",
        },
    },
    {
        "slug": "architecture-privacy",
        "group": "architecture-plans",
        "sections": ["architecture-privacy"],
        "en": {
            "nav": "Privacy, Storage & WAL",
            "title": "Local-First Architecture, Privacy & WAL Recovery — TauSQL Documentation",
            "h1": "Local-First Architecture, Privacy & WAL Recovery",
            "description": "Where TauSQL stores main.duckdb, settings, and history locally, how automatic WAL recovery protects your data, and strict network and privacy boundaries.",
            "lead": "",
        },
        "ja": {
            "nav": "プライバシー・保存先・WAL",
            "title": "ローカル完結・プライバシー・保存先・WAL 自動復旧 — TauSQL ドキュメント",
            "h1": "ローカル完結・プライバシー・WAL 自動復旧",
            "description": "main.duckdb や設定・履歴のローカル保存先、破損時の WAL 自動復旧の仕組み、アカウント不要・テレメトリなしのプライバシー方針を解説します。",
            "lead": "",
        },
    },
    {
        "slug": "plans-licensing",
        "group": "architecture-plans",
        "sections": ["plans-licensing"],
        "en": {
            "nav": "Core vs Pro & Trial",
            "title": "Core vs Pro, 10-Day Trial & Licensing — TauSQL Documentation",
            "h1": "Core vs Pro, 10-Day Trial & Licensing",
            "description": "Compare TauSQL Core (free forever) and Pro (Monthly, Yearly, Lifetime), learn how the 10-day full trial works with no data loss, and review the SQL editor policy.",
            "lead": "",
        },
        "ja": {
            "nav": "Core と Pro・10日間試用",
            "title": "Core と Pro・10 日間試用・ライセンス管理 — TauSQL ドキュメント",
            "h1": "Core と Pro・10 日間試用・ライセンス管理",
            "description": "無料プラン Core と有料プラン Pro（月額・年額・買い切り）の機能比較、10 日間フル試用の仕組み、ライセンス管理と SQL エディタ方針を解説します。",
            "lead": "",
        },
    },
    {
        "slug": "shortcuts",
        "group": "architecture-plans",
        "sections": ["shortcuts"],
        "en": {
            "nav": "Keyboard Shortcuts",
            "title": "Keyboard Shortcuts — TauSQL Documentation",
            "h1": "Keyboard Shortcuts",
            "description": "Complete keyboard shortcut reference for TauSQL on macOS and Windows: run and cancel SQL, format queries, open/save .sql files, and copy or select result rows.",
            "lead": "",
        },
        "ja": {
            "nav": "ショートカット一覧",
            "title": "キーボードショートカット一覧 — TauSQL ドキュメント",
            "h1": "キーボードショートカット一覧",
            "description": "macOS / Windows で使える TauSQL のキーボードショートカット一覧。SQL 実行・キャンセル・整形、.sql ファイル操作、結果グリッドのコピー操作をまとめています。",
            "lead": "",
        },
    },
    {
        "slug": "troubleshooting",
        "group": "architecture-plans",
        "sections": ["troubleshooting"],
        "en": {
            "nav": "Troubleshooting & FAQ",
            "title": "Troubleshooting & FAQ — TauSQL Documentation",
            "h1": "Troubleshooting & FAQ",
            "description": "Answers to common TauSQL questions: database lock conflicts, multi-sheet Excel imports, WAL recovery files, Excel export limits, Shift_JIS exports, Quack SSL/tokens, and trial expiration.",
            "lead": "",
        },
        "ja": {
            "nav": "トラブルシューティング・FAQ",
            "title": "トラブルシューティング・FAQ — TauSQL ドキュメント",
            "h1": "トラブルシューティング・FAQ",
            "description": "ロック競合エラー、複数シート Excel の扱い、WAL 復旧ファイル、Excel 書き出し上限、Shift_JIS 文字変換、Quack トークンや試用終了後の挙動などよくある質問に回答します。",
            "lead": "",
        },
    },
]

UI_STRINGS = {
    "en": {
        "skip": "Skip to content",
        "open_nav": "Open navigation",
        "close_nav": "Close navigation",
        "search_aria": "Search documentation",
        "search_label": "Search documentation…",
        "search_placeholder": "Search TauSQL docs (e.g. DuckDB UI, Structure, Stats, Quack, shortcuts)…",
        "product": "Product",
        "product_footer": "Product Page",
        "lang_aria": "Language switcher",
        "switch_theme": "Switch theme",
        "download": "Download",
        "nav_aria": "Documentation navigation",
        "docs_crumb": "Documentation",
        "version": VERSION_EN,
        "prev_label": "← Previous",
        "next_label": "Next →",
        "pager_aria": "Page navigation",
        "toc_title": "On this page",
        "back_to_top": "↑ Back to top",
        "other_lang_footer": "日本語ドキュメント",
        "privacy": "Privacy Policy",
        "terms": "Terms of Service",
        "hint_nav": "navigate",
        "hint_jump": "jump",
        "hint_close": "close",
        "og_locale": "en_US",
        "og_locale_alt": "ja_JP",
    },
    "ja": {
        "skip": "本文へ移動",
        "open_nav": "ナビゲーションを開く",
        "close_nav": "ナビゲーションを閉じる",
        "search_aria": "ドキュメントを検索",
        "search_label": "ドキュメントを検索…",
        "search_placeholder": "TauSQL ドキュメントを検索（例: DuckDB UI, Structure, 統計, Quack, ショートカット）…",
        "product": "製品ページ",
        "product_footer": "製品ページ",
        "lang_aria": "言語切替",
        "switch_theme": "テーマを切り替え",
        "download": "ダウンロード",
        "nav_aria": "ドキュメントナビゲーション",
        "docs_crumb": "ドキュメント",
        "version": VERSION_JA,
        "prev_label": "← 前のページ",
        "next_label": "次のページ →",
        "pager_aria": "ページ移動",
        "toc_title": "このページの内容",
        "back_to_top": "↑ ページの先頭へ",
        "other_lang_footer": "English Docs",
        "privacy": "プライバシーポリシー",
        "terms": "利用規約",
        "hint_nav": "移動",
        "hint_jump": "決定",
        "hint_close": "閉じる",
        "og_locale": "ja_JP",
        "og_locale_alt": "en_US",
    },
}


class TextExtractor(HTMLParser):
    """Strip HTML tags cleanly while skipping .heading-anchor and .badge when requested."""

    def __init__(self, skip_classes: set[str] | None = None) -> None:
        super().__init__()
        self.skip_classes = skip_classes or set()
        self._skip_depth = 0
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self._skip_depth > 0:
            if tag not in {"br", "img", "hr", "input", "meta", "link"}:
                self._skip_depth += 1
            return
        if tag in {"script", "style", "svg"}:
            self._skip_depth = 1
            return
        attr_map = dict(attrs)
        classes = set((attr_map.get("class") or "").split())
        if classes & self.skip_classes:
            self._skip_depth = 1
            return
        if tag in {"br", "p", "div", "li", "tr", "td", "th", "h1", "h2", "h3", "h4", "summary"}:
            self.parts.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if self._skip_depth > 0:
            self._skip_depth -= 1
            return
        if tag in {"p", "div", "li", "tr", "td", "th", "h1", "h2", "h3", "h4", "summary"}:
            self.parts.append(" ")

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0:
            self.parts.append(data)

    def get_text(self) -> str:
        return re.sub(r"\s+", " ", "".join(self.parts)).strip()


def html_to_text(fragment: str, skip_classes: set[str] | None = None) -> str:
    parser = TextExtractor(skip_classes=skip_classes)
    parser.feed(fragment)
    parser.close()
    return parser.get_text()


def page_href(current_slug: str, target_slug: str, anchor: str = "") -> str:
    """Compute a clean relative URL between two docs pages within the same language."""
    if current_slug == target_slug:
        if anchor:
            return f"#{anchor}"
        return "./"
    if current_slug == "":
        base = f"{target_slug}/" if target_slug else "./"
    else:
        base = f"../{target_slug}/" if target_slug else "../"
    return f"{base}#{anchor}" if anchor else base


def lang_switch_href(lang: str, slug: str) -> str:
    """Compute the relative URL to the paired page in the other language."""
    if lang == "en":
        if slug == "":
            return "ja/"
        return f"../ja/{slug}/"
    # lang == "ja"
    if slug == "":
        return "../"
    return f"../../{slug}/"


def canonical_url(lang: str, slug: str) -> str:
    prefix = f"{DOCS_BASE_URL}/ja" if lang == "ja" else DOCS_BASE_URL
    return f"{prefix}/{slug}/" if slug else f"{prefix}/"


def find_h3_ids(section_html: str) -> list[str]:
    return re.findall(r'<h3\s+[^>]*id="([^"]+)"', section_html)


@cache
def asset_version(filename: str) -> str:
    """Return a short content hash for cache-busting static doc assets."""
    data = (ASSETS_DIR / filename).read_bytes()
    return hashlib.sha256(data).hexdigest()[:10]


def build_anchor_map(lang: str) -> dict[str, str]:
    """Map every section[id] and h3[id] to its owning page slug."""
    anchor_map: dict[str, str] = {}
    for page in PAGES:
        slug = page["slug"]
        for sec_id in page["sections"]:
            anchor_map[sec_id] = slug
            sec_html = (SRC_DIR / lang / f"{sec_id}.html").read_text(encoding="utf-8")
            for h3_id in find_h3_ids(sec_html):
                anchor_map[h3_id] = slug
    return anchor_map


def rewrite_internal_links(fragment: str, current_slug: str, anchor_map: dict[str, str]) -> str:
    """Adjust relative parent links for subpages and rewrite cross-page #anchor links."""
    # Original partials were written relative to docs/ (EN) or docs/ja/ (JA).
    # Subpages live one directory deeper, so parent-relative href="../..." needs one more "../".
    if current_slug:
        fragment = re.sub(r'(href=")(\.\./[^"]*")', r"\1../\2", fragment)

    def repl(match: re.Match[str]) -> str:
        prefix, anchor, quote = match.group(1), match.group(2), match.group(3)
        target_slug = anchor_map.get(anchor)
        if target_slug is None or target_slug == current_slug:
            return match.group(0)
        new_href = page_href(current_slug, target_slug, anchor)
        return f"{prefix}{new_href}{quote}"

    return re.sub(r'(href=")#([^"]+)(")', repl, fragment)


def promote_single_section(section_html: str) -> str:
    """For single-section pages, add is-single-page class and promote the direct h2 to h1."""
    updated = re.sub(
        r'^<section class="doc-section"',
        '<section class="doc-section is-single-page"',
        section_html,
        count=1,
    )
    updated = re.sub(
        r"<h2>(.*?)</h2>",
        r"<h1>\1</h1>",
        updated,
        count=1,
        flags=re.S,
    )
    return updated


def indent_block(text: str, spaces: int) -> str:
    pad = " " * spaces
    lines = text.splitlines()
    return "\n".join((pad + line if line.strip() else "") for line in lines)


def build_search_index(lang: str, anchor_map: dict[str, str]) -> list[dict[str, Any]]:
    """Build cross-page search entries for all pages, sections, and h3 subsections."""
    entries: list[dict[str, Any]] = []
    group_names = {g["id"]: g[lang] for g in GROUPS}

    for page in PAGES:
        slug = page["slug"]
        meta = page[lang]
        group_label = group_names[page["group"]]

        for idx, sec_id in enumerate(page["sections"]):
            sec_html = (SRC_DIR / lang / f"{sec_id}.html").read_text(encoding="utf-8")
            m_kw = re.search(r'data-keywords="([^"]*)"', sec_html)
            keywords = html.unescape(m_kw.group(1)) if m_kw else ""

            m_h2 = re.search(r"<h2[^>]*>(.*?)</h2>", sec_html, re.S)
            sec_title = html_to_text(m_h2.group(1), skip_classes={"heading-anchor", "badge"}) if m_h2 else meta["nav"]

            m_p = re.search(r"<p[^>]*>(.*?)</p>", sec_html, re.S)
            snippet = html_to_text(m_p.group(1))[:140] if m_p else meta["description"][:140]

            full_text = html_to_text(sec_html, skip_classes={"heading-anchor"})
            haystack = " ".join(
                filter(None, [meta["nav"], meta["h1"], sec_title, group_label, keywords, full_text])
            ).lower()

            entries.append(
                {
                    "page": slug,
                    "id": sec_id,
                    "title": sec_title,
                    "group": group_label,
                    "isPageTop": idx == 0,
                    "snippet": snippet,
                    "haystack": haystack,
                }
            )

            # Index h3[id] subsections
            h3_matches = list(re.finditer(r'<h3\s+[^>]*id="([^"]+)"[^>]*>(.*?)</h3>', sec_html, re.S))
            for h_idx, hm in enumerate(h3_matches):
                h3_id = hm.group(1)
                h3_title = html_to_text(hm.group(2), skip_classes={"heading-anchor", "badge"})
                start = hm.end()
                end = h3_matches[h_idx + 1].start() if h_idx + 1 < len(h3_matches) else len(sec_html)
                sub_chunk = sec_html[start:end]
                m_sub_p = re.search(r"<p[^>]*>(.*?)</p>", sub_chunk, re.S)
                sub_snippet = html_to_text(m_sub_p.group(1))[:140] if m_sub_p else snippet
                sub_text = html_to_text(sub_chunk, skip_classes={"heading-anchor"})
                entries.append(
                    {
                        "page": slug,
                        "id": h3_id,
                        "title": h3_title,
                        "group": sec_title,
                        "isPageTop": False,
                        "snippet": sub_snippet,
                        "haystack": f"{h3_title} {sec_title} {group_label} {sub_text}".lower(),
                    }
                )

    return entries


def render_sidebar(lang: str, current_slug: str) -> str:
    blocks: list[str] = []
    for group in GROUPS:
        group_pages = [p for p in PAGES if p["group"] == group["id"]]
        items_html: list[str] = []
        for p in group_pages:
            href = page_href(current_slug, p["slug"])
            is_active = p["slug"] == current_slug
            cls = "nav-link is-active" if is_active else "nav-link"
            aria = ' aria-current="page"' if is_active else ""
            label = html.escape(p[lang]["nav"])
            items_html.append(f' <li><a class="{cls}" href="{href}"{aria}>{label}</a></li>')
        blocks.append(
            f' <div class="nav-group">\n'
            f' <p class="nav-group-title">{html.escape(group[lang])}</p>\n'
            f' <ul class="nav-list">\n'
            + "\n".join(items_html)
            + "\n </ul>\n"
            f" </div>"
        )
    return "\n\n".join(blocks)


def render_pager(lang: str, page_index: int) -> str:
    ui = UI_STRINGS[lang]
    current_slug = PAGES[page_index]["slug"]
    prev_page = PAGES[page_index - 1] if page_index > 0 else None
    next_page = PAGES[page_index + 1] if page_index + 1 < len(PAGES) else None

    if prev_page:
        prev_href = page_href(current_slug, prev_page["slug"])
        prev_html = (
            f' <a class="pager-link is-prev" href="{prev_href}">\n'
            f' <span class="pager-dir">{html.escape(ui["prev_label"])}</span>\n'
            f' <span class="pager-title">{html.escape(prev_page[lang]["nav"])}</span>\n'
            f" </a>"
        )
    else:
        prev_html = ' <div class="pager-spacer" aria-hidden="true"></div>'

    if next_page:
        next_href = page_href(current_slug, next_page["slug"])
        next_html = (
            f' <a class="pager-link is-next" href="{next_href}">\n'
            f' <span class="pager-dir">{html.escape(ui["next_label"])}</span>\n'
            f' <span class="pager-title">{html.escape(next_page[lang]["nav"])}</span>\n'
            f" </a>"
        )
    else:
        next_html = ""

    inner = "\n".join(part for part in [prev_html, next_html] if part)
    return (
        f' <nav class="docs-pager" aria-label="{html.escape(ui["pager_aria"])}">\n'
        f"{inner}\n"
        f" </nav>"
    )


def render_page(lang: str, page_index: int, anchor_map: dict[str, str]) -> str:
    page = PAGES[page_index]
    slug = page["slug"]
    meta = page[lang]
    ui = UI_STRINGS[lang]
    is_overview = bool(page.get("is_overview"))
    is_single_section = (not is_overview) and len(page["sections"]) == 1

    # Depth from product/tausql/docs/
    depth = (1 if lang == "ja" else 0) + (1 if slug else 0)
    assets_prefix = ("../" * depth) + "assets/"
    product_prefix = "../" * (depth + 1)
    site_prefix = "../" * (depth + 3)
    docs_root_attr = "../" if slug else "./"
    home_docs_href = "../" if slug else "./"
    other_lang = "ja" if lang == "en" else "en"
    other_href = lang_switch_href(lang, slug)

    en_url = canonical_url("en", slug)
    ja_url = canonical_url("ja", slug)
    self_url = ja_url if lang == "ja" else en_url

    # Breadcrumb HTML & JSON-LD
    if is_overview:
        breadcrumb_html = (
            f' <div class="breadcrumb">\n'
            f' <a href="{site_prefix}">TauLeap</a>\n'
            f' <span aria-hidden="true">/</span>\n'
            f' <a href="{product_prefix}">TauSQL</a>\n'
            f' <span aria-hidden="true">/</span>\n'
            f' <span>{html.escape(ui["docs_crumb"])}</span>\n'
            f' <span class="version-pill">{html.escape(ui["version"])}</span>\n'
            f" </div>"
        )
        breadcrumb_ld_items = [
            {"@type": "ListItem", "position": 1, "name": "TauLeap", "item": f"{SITE_ORIGIN}/"},
            {"@type": "ListItem", "position": 2, "name": "TauSQL", "item": f"{SITE_ORIGIN}/product/tausql/"},
            {"@type": "ListItem", "position": 3, "name": ui["docs_crumb"], "item": self_url},
        ]
    else:
        breadcrumb_html = (
            f' <div class="breadcrumb">\n'
            f' <a href="{site_prefix}">TauLeap</a>\n'
            f' <span aria-hidden="true">/</span>\n'
            f' <a href="{product_prefix}">TauSQL</a>\n'
            f' <span aria-hidden="true">/</span>\n'
            f' <a href="{home_docs_href}">{html.escape(ui["docs_crumb"])}</a>\n'
            f' <span aria-hidden="true">/</span>\n'
            f' <span>{html.escape(meta["nav"])}</span>\n'
            f' <span class="version-pill">{html.escape(ui["version"])}</span>\n'
            f" </div>"
        )
        breadcrumb_ld_items = [
            {"@type": "ListItem", "position": 1, "name": "TauLeap", "item": f"{SITE_ORIGIN}/"},
            {"@type": "ListItem", "position": 2, "name": "TauSQL", "item": f"{SITE_ORIGIN}/product/tausql/"},
            {"@type": "ListItem", "position": 3, "name": ui["docs_crumb"], "item": canonical_url(lang, "")},
            {"@type": "ListItem", "position": 4, "name": meta["nav"], "item": self_url},
        ]

    # Article body
    body_parts: list[str] = [breadcrumb_html]

    if is_overview:
        hero_html = (SRC_DIR / lang / "_hero.html").read_text(encoding="utf-8").strip()
        hero_html = rewrite_internal_links(hero_html, slug, anchor_map)
        body_parts.append(hero_html)
    elif not is_single_section:
        body_parts.append(
            f' <h1 class="docs-hero-title">{html.escape(meta["h1"])}</h1>\n'
            f' <p class="docs-page-lead">{html.escape(meta["lead"])}</p>'
        )

    for sec_id in page["sections"]:
        sec_html = (SRC_DIR / lang / f"{sec_id}.html").read_text(encoding="utf-8").strip()
        if is_single_section:
            sec_html = promote_single_section(sec_html)
        sec_html = rewrite_internal_links(sec_html, slug, anchor_map)
        body_parts.append(sec_html)

    body_parts.append(render_pager(lang, page_index))

    article_content = "\n\n".join(body_parts)

    # Language switcher markup
    if lang == "en":
        lang_switch_html = (
            f' <span class="is-current" aria-current="page">EN</span>\n'
            f' <a href="{other_href}" hreflang="ja" lang="ja" data-lang-switch="ja">日本語</a>'
        )
    else:
        lang_switch_html = (
            f' <a href="{other_href}" hreflang="en" lang="en" data-lang-switch="en">EN</a>\n'
            f' <span class="is-current" aria-current="page">日本語</span>'
        )

    tech_article_ld = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "TechArticle",
            "headline": meta["h1"],
            "description": meta["description"],
            "inLanguage": lang,
            "dateModified": UPDATED_DATE,
            "url": self_url,
            "author": {"@type": "Organization", "name": "TauLeap", "url": SITE_ORIGIN},
            "publisher": {"@type": "Organization", "name": "TauLeap", "url": SITE_ORIGIN},
            "about": {
                "@type": "SoftwareApplication",
                "name": "TauSQL",
                "applicationCategory": "DeveloperApplication",
                "operatingSystem": "macOS, Windows",
                "url": f"{SITE_ORIGIN}/product/tausql/",
            },
        },
        ensure_ascii=False,
        indent=2,
    )
    breadcrumb_ld = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": breadcrumb_ld_items,
        },
        ensure_ascii=False,
        indent=2,
    )

    sidebar_html = render_sidebar(lang, slug)
    css_href = f"{assets_prefix}docs.css?v={asset_version('docs.css')}"
    search_index_js = f"{assets_prefix}docs-search-{lang}.js?v={asset_version(f'docs-search-{lang}.js')}"
    docs_js = f"{assets_prefix}docs.js?v={asset_version('docs.js')}"

    return f"""<!DOCTYPE html>
<html lang="{lang}" data-theme="light" data-doc-page="{slug}" data-docs-root="{docs_root_attr}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(meta["title"])}</title>
  <meta name="description" content="{html.escape(meta["description"])}">
  <link rel="canonical" href="{self_url}">
  <link rel="alternate" hreflang="en" href="{en_url}">
  <link rel="alternate" hreflang="ja" href="{ja_url}">
  <link rel="alternate" hreflang="x-default" href="{en_url}">
  <meta property="og:type" content="article">
  <meta property="og:locale" content="{ui["og_locale"]}">
  <meta property="og:locale:alternate" content="{ui["og_locale_alt"]}">
  <meta property="og:url" content="{self_url}">
  <meta property="og:title" content="{html.escape(meta["title"])}">
  <meta property="og:description" content="{html.escape(meta["description"])}">
  <meta property="og:image" content="{SITE_ORIGIN}/product/tausql/assets/hero.png">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html.escape(meta["title"])}">
  <meta name="twitter:description" content="{html.escape(meta["description"])}">
  <meta name="twitter:image" content="{SITE_ORIGIN}/product/tausql/assets/hero.png">
  <link rel="icon" href="{product_prefix}assets/icon.png" type="image/png">
  <link rel="apple-touch-icon" href="{product_prefix}assets/icon.png">
  <script>
    (function () {{
      try {{
        var saved = localStorage.getItem("tausql-docs-theme");
        var theme =
          saved === "dark" || saved === "light"
            ? saved
            : window.matchMedia &&
                window.matchMedia("(prefers-color-scheme: dark)").matches
              ? "dark"
              : "light";
        document.documentElement.setAttribute("data-theme", theme);
      }} catch (e) {{}}
    }})();
  </script>
  <link rel="stylesheet" href="{css_href}">
  <script type="application/ld+json">
{indent_block(tech_article_ld, 2)}
  </script>
  <script type="application/ld+json">
{indent_block(breadcrumb_ld, 2)}
  </script>
</head>
<body id="top">
  <a class="skip-link" href="#docsMain">{html.escape(ui["skip"])}</a>

  <header class="docs-header">
    <div class="docs-header-inner">
      <div class="header-left">
        <button type="button" class="sidebar-toggle" id="sidebarToggle" aria-expanded="false" aria-controls="docsSidebar" aria-label="{html.escape(ui["open_nav"])}">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><line x1="4" y1="7" x2="20" y2="7"/><line x1="4" y1="12" x2="20" y2="12"/><line x1="4" y1="17" x2="20" y2="17"/></svg>
        </button>
        <a class="brand-link" href="{home_docs_href}">
          <img class="brand-icon" src="{product_prefix}assets/icon.png" width="24" height="24" alt="">
          <span>TauSQL</span>
          <span class="brand-badge">Docs</span>
        </a>
      </div>

      <div class="header-search-wrap">
        <button type="button" class="search-trigger" id="searchTrigger" aria-label="{html.escape(ui["search_aria"])}">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
          <span class="search-trigger-label">{html.escape(ui["search_label"])}</span>
          <span class="search-kbd">⌘K</span>
        </button>
      </div>

      <div class="header-right">
        <a class="header-nav-link" href="{product_prefix}">{html.escape(ui["product"])}</a>
        <div class="lang-switch" role="navigation" aria-label="{html.escape(ui["lang_aria"])}">
{lang_switch_html}
        </div>
        <button type="button" class="icon-btn" id="themeToggle" aria-label="{html.escape(ui["switch_theme"])}">
          <svg class="icon-moon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>
          <svg class="icon-sun" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/></svg>
        </button>
        <a class="header-cta" href="https://github.com/tau-leap/tausql/releases/latest" target="_blank" rel="noopener noreferrer">{html.escape(ui["download"])}</a>
      </div>
    </div>
  </header>

  <div class="sidebar-backdrop" id="sidebarBackdrop"></div>

  <div class="docs-shell">
    <aside class="docs-sidebar" id="docsSidebar" aria-label="{html.escape(ui["nav_aria"])}">
      <div class="sidebar-mobile-head">
        <a class="brand-link" href="{home_docs_href}">
          <img class="brand-icon" src="{product_prefix}assets/icon.png" width="22" height="22" alt="">
          <span>TauSQL Docs</span>
        </a>
        <button type="button" class="icon-btn" id="sidebarClose" aria-label="{html.escape(ui["close_nav"])}">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>

      <nav>
{sidebar_html}
      </nav>
    </aside>

    <main class="docs-main" id="docsMain">
      <article class="docs-article" id="docsArticle">
{article_content}

        <footer class="docs-footer">
          <div>© 2026 TauLeap · DuckDB is a trademark of DuckDB Foundation.</div>
          <div class="docs-footer-links">
            <a href="{product_prefix}">{html.escape(ui["product_footer"])}</a>
            <a href="{other_href}" hreflang="{other_lang}" lang="{other_lang}" data-lang-switch="{other_lang}">{html.escape(ui["other_lang_footer"])}</a>
            <a href="{product_prefix}privacy-policy.html">{html.escape(ui["privacy"])}</a>
            <a href="{product_prefix}terms-of-service.html">{html.escape(ui["terms"])}</a>
            <a href="mailto:support@tauleap.com">support@tauleap.com</a>
          </div>
        </footer>
      </article>
    </main>

    <aside class="docs-toc" aria-label="{html.escape(ui["toc_title"])}">
      <p class="toc-title">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="12" x2="15" y2="12"/><line x1="3" y1="18" x2="18" y2="18"/></svg>
        {html.escape(ui["toc_title"])}
      </p>
      <ul class="toc-list" id="tocList"></ul>
      <a class="toc-top-btn" href="#top">{html.escape(ui["back_to_top"])}</a>
    </aside>
  </div>

  <!-- Quick Search Modal (⌘K / /) -->
  <div class="search-modal" id="searchModal" role="dialog" aria-modal="true" aria-label="{html.escape(ui["search_aria"])}" hidden>
    <div class="search-backdrop" id="searchBackdrop"></div>
    <div class="search-dialog">
      <div class="search-input-row">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
        <input type="search" class="search-input" id="searchInput" placeholder="{html.escape(ui["search_placeholder"])}" autocomplete="off" spellcheck="false">
        <kbd>Esc</kbd>
      </div>
      <ul class="search-results" id="searchResults" role="listbox"></ul>
      <div class="search-footer">
        <div class="search-hints">
          <span><kbd>↑</kbd> <kbd>↓</kbd> {html.escape(ui["hint_nav"])}</span>
          <span><kbd>↵</kbd> {html.escape(ui["hint_jump"])}</span>
          <span><kbd>Esc</kbd> {html.escape(ui["hint_close"])}</span>
        </div>
        <span>TauSQL Docs</span>
      </div>
    </div>
  </div>

  <script src="{search_index_js}" defer></script>
  <script src="{docs_js}" defer></script>
</body>
</html>
"""


def build_all() -> None:
    group_maps = {lang: {g["id"]: g[lang] for g in GROUPS} for lang in ("en", "ja")}
    for lang in ("en", "ja"):
        anchor_map = build_anchor_map(lang)
        search_entries = build_search_index(lang, anchor_map)
        page_entries = [
            {
                "page": p["slug"],
                "id": "",
                "title": p[lang]["nav"],
                "group": group_maps[lang][p["group"]],
                "snippet": (p[lang]["lead"] or p[lang]["description"])[:140],
            }
            for p in PAGES
        ]

        # Write search index & anchor map JS
        search_js = (
            "// Auto-generated by product/tausql/docs/build.py — do not edit directly.\n"
            f"window.TAUSQL_DOCS_ANCHORS = {json.dumps(anchor_map, ensure_ascii=False)};\n"
            f"window.TAUSQL_DOCS_PAGES = {json.dumps(page_entries, ensure_ascii=False)};\n"
            f"window.TAUSQL_DOCS_SEARCH = {json.dumps(search_entries, ensure_ascii=False)};\n"
        )
        (ASSETS_DIR / f"docs-search-{lang}.js").write_text(search_js, encoding="utf-8")
        asset_version.cache_clear()

        base_dir = DOCS_DIR / "ja" if lang == "ja" else DOCS_DIR
        for i, page in enumerate(PAGES):
            slug = page["slug"]
            out_dir = base_dir / slug if slug else base_dir
            out_dir.mkdir(parents=True, exist_ok=True)
            out_file = out_dir / "index.html"
            out_file.write_text(render_page(lang, i, anchor_map), encoding="utf-8")

        print(f"[{lang}] Generated {len(PAGES)} pages + {len(search_entries)} search entries + {len(anchor_map)} anchor mappings.")


if __name__ == "__main__":
    build_all()
