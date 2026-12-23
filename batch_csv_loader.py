from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
import numpy as np


def _parse_paise(raw: str) -> int:
    cleaned = raw.strip().replace(",", "")
    try:
        inr = Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid amount: {raw!r}") from exc

    if not inr.is_finite() or inr < 0:
        raise ValueError(f"Negative/non-finite amount: {raw!r}")

    return int((inr * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def load_one_csv_paise(path: Path, col: str = "amount_inr") -> tuple[Path, np.ndarray]:
    values: list[int] = []
    with path.open(mode="r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or col not in reader.fieldnames:
            raise ValueError(f"Missing column {col!r} in {path.name}")

        for line_no, row in enumerate(reader, start=2):
            if (row.get("status") or "").strip().upper() != "POSTED":
                continue
            raw = (row.get(col) or "").strip()
            if not raw:
                continue
            try:
                values.append(_parse_paise(raw))
            except ValueError as exc:
                raise ValueError(f"{path.name}:{line_no} -> {exc}") from exc

    return path, np.asarray(values, dtype=np.int64)


def load_many_csvs_fast(
    paths: list[Path], max_workers: int = 4
) -> tuple[dict[str, np.ndarray], list[str]]:
    results: dict[str, np.ndarray] = {}
    errors: list[str] = []

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {pool.submit(load_one_csv_paise, p): p for p in paths}

        for future in as_completed(futures):
            src = futures[future]
            try:
                path, arr = future.result()
                results[path.name] = arr
            except Exception as exc:
                errors.append(f"{src.name}: {exc}")

    return results, errors


def _create_sample_exports(exports_dir: Path) -> None:
    exports_dir.mkdir(parents=True, exist_ok=True)
    (exports_dir / "2026_11_expenses.csv").write_text(
        "txn_id,date,amount_inr,status\n"
        "E1,2026-11-02,12000.00,POSTED\n"
        "E2,2026-11-15,450.50,VOID\n",
        encoding="utf-8",
    )
    (exports_dir / "2026_12_expenses.csv").write_text(
        "txn_id,date,amount_inr,status\n"
        "E3,2026-12-03,999.00,POSTED\n"
        "E4,2026-12-10,1500.25,POSTED\n",
        encoding="utf-8",
    )


def main() -> None:
    exports_dir = Path("exports")
    files = sorted(exports_dir.glob("*.csv"))

    if not files:
        _create_sample_exports(exports_dir)
        files = sorted(exports_dir.glob("*.csv"))

    arrays_by_file, errors = load_many_csvs_fast(files, max_workers=4)

    all_paise = (
        np.concatenate(list(arrays_by_file.values()))
        if arrays_by_file
        else np.empty(0, dtype=np.int64)
    )

    total_inr = Decimal(int(all_paise.sum())) / Decimal("100")
    print(f"Loaded files: {len(arrays_by_file)} | Rows: {all_paise.size} | Total: Rs. {total_inr:.2f}")

    if errors:
        print("Skipped with errors:")
        for err in errors:
            print(" -", err)


if __name__ == "__main__":
    main()
