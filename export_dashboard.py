from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3


def build_report_payload(db_path: Path) -> dict:
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found: {db_path}")

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    try:
        runs_rows = conn.execute(
            """
            SELECT
                id,
                files_imported,
                files_skipped_dup,
                rows_imported,
                total_paise,
                created_at
            FROM batch_runs
            ORDER BY id DESC;
            """
        ).fetchall()

        files_rows = conn.execute(
            """
            SELECT
                id,
                batch_run_id,
                file_name,
                sha256,
                row_count,
                total_paise,
                imported_at
            FROM imported_files
            ORDER BY id DESC;
            """
        ).fetchall()
    finally:
        conn.close()

    runs = [dict(r) for r in runs_rows]
    files = [dict(f) for f in files_rows]

    total_paise = sum(int(f["total_paise"]) for f in files)
    files_imported = len(files)
    rows_imported = sum(int(f["row_count"]) for f in files)
    files_skipped_dup = sum(int(r["files_skipped_dup"]) for r in runs)

    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "source_db": db_path.name,
        "summary": {
            "total_paise": total_paise,
            "files_imported": files_imported,
            "rows_imported": rows_imported,
            "files_skipped_dup": files_skipped_dup,
            "runs_count": len(runs),
        },
        "runs": runs,
        "files": files,
    }


def export_report_json(
    db_path: Path = Path("ledger_audit.db"),
    out_path: Path = Path("static/report.json"),
) -> Path:
    payload = build_report_payload(db_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    # Atomic write: partial/corrupt JSON kabhi browser ko nahi dikhega
    tmp_path = out_path.with_suffix(".json.tmp")
    tmp_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    tmp_path.replace(out_path)
    return out_path


def main() -> None:
    out = export_report_json()
    print(f"Exported {out}")


if __name__ == "__main__":
    main()
