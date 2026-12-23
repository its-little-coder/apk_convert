import hashlib
import os
import sqlite3
import threading
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from kivy.app import App
from kivy.clock import Clock
from kivy.utils import platform

import batch_csv_loader
import export_dashboard

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "ledger_audit.db"
EXPORTS_DIR = BASE_DIR / "exports"
STATIC_DIR = BASE_DIR / "static"


def init_db() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS batch_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            files_imported INTEGER,
            files_skipped_dup INTEGER,
            rows_imported INTEGER,
            total_paise INTEGER,
            created_at TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS imported_files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            batch_run_id INTEGER,
            file_name TEXT,
            sha256 TEXT UNIQUE,
            row_count INTEGER,
            total_paise INTEGER,
            imported_at TEXT
        )
    """)
    conn.commit()
    conn.close()


def sync_csv_to_db() -> None:
    init_db()
    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    files = sorted(EXPORTS_DIR.glob("*.csv"))
    if not files:
        batch_csv_loader._create_sample_exports(EXPORTS_DIR)
        files = sorted(EXPORTS_DIR.glob("*.csv"))

    arrays_by_file, _ = batch_csv_loader.load_many_csvs_fast(files)
    conn = sqlite3.connect(DB_PATH)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    cur = conn.execute(
        "INSERT INTO batch_runs (files_imported, files_skipped_dup, rows_imported, total_paise, created_at) VALUES (0, 0, 0, 0, ?)",
        (now,),
    )
    run_id = cur.lastrowid

    imported_count = 0
    skipped_count = 0
    total_rows = 0
    grand_paise = 0

    for fpath in files:
        if fpath.name not in arrays_by_file:
            continue
        file_hash = hashlib.sha256(fpath.read_bytes()).hexdigest()
        exists = conn.execute("SELECT 1 FROM imported_files WHERE sha256 = ?", (file_hash,)).fetchone()
        if exists:
            skipped_count += 1
            continue

        arr = arrays_by_file[fpath.name]
        row_cnt = int(arr.size)
        paise_sum = int(arr.sum())

        conn.execute(
            "INSERT INTO imported_files (batch_run_id, file_name, sha256, row_count, total_paise, imported_at) VALUES (?, ?, ?, ?, ?, ?)",
            (run_id, fpath.name, file_hash, row_cnt, paise_sum, now),
        )
        imported_count += 1
        total_rows += row_cnt
        grand_paise += paise_sum

    conn.execute(
        "UPDATE batch_runs SET files_imported=?, files_skipped_dup=?, rows_imported=?, total_paise=? WHERE id=?",
        (imported_count, skipped_count, total_rows, grand_paise, run_id),
    )
    conn.commit()
    conn.close()
    export_dashboard.export_report_json(DB_PATH, STATIC_DIR / "report.json")


class StaticHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC_DIR), **kwargs)


def start_server():
    server = ThreadingHTTPServer(("127.0.0.1", 8765), StaticHandler)
    server.serve_forever()


class LedgerApp(App):
    def build(self):
        sync_csv_to_db()
        threading.Thread(target=start_server, daemon=True).start()
        if platform == "android":
            Clock.schedule_once(self.open_webview, 0.5)
        from kivy.uix.label import Label
        return Label(text="Loading Dashboard...")

    def open_webview(self, _dt):
        from jnius import autoclass
        from android.runnable import run_on_ui_thread

        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        WebView = autoclass("android.webkit.WebView")
        WebViewClient = autoclass("android.webkit.WebViewClient")

        @run_on_ui_thread
        def _create():
            activity = PythonActivity.mActivity
            webview = WebView(activity)
            settings = webview.getSettings()
            settings.setJavaScriptEnabled(True)
            settings.setAllowFileAccess(True)
            webview.setWebViewClient(WebViewClient())
            activity.setContentView(webview)
            webview.loadUrl("http://127.0.0")

        _create()


if __name__ == "__main__":
    LedgerApp().run()
