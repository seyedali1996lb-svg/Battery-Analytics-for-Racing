"""Lightweight SQLite tracker for technical briefings and simulation runs."""

from __future__ import annotations

import argparse
import contextlib
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

try:
    from briefings.lint_briefing import lint_file
except ImportError:
    from lint_briefing import lint_file

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "briefings.db"


@contextlib.contextmanager
def get_connection(db_path: Path = DEFAULT_DB_PATH):
    """Open a SQLite connection, ensure schema exists, and close on exit."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS briefings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                char_count INTEGER NOT NULL,
                lint_score INTEGER NOT NULL,
                lint_passed INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'draft',
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sim_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                race TEXT NOT NULL,
                scenario TEXT NOT NULL,
                peak_speed_kmh REAL,
                lap_time_s REAL,
                regen_mj REAL,
                notes TEXT,
                created_at TEXT NOT NULL
            );
            """
        )
        yield conn
    finally:
        conn.close()


def _extract_title(md_path: Path) -> str:
    for line in md_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped[2:].strip()
    return md_path.stem


def scan_briefings(
    briefings_dir: Path | None = None,
    db_path: Path = DEFAULT_DB_PATH,
) -> list[dict]:
    """Scan markdown files in briefings_dir, lint them, and upsert into SQLite."""
    target_dir = briefings_dir or Path(__file__).resolve().parent
    now = datetime.now(timezone.utc).isoformat()
    results = []

    with get_connection(db_path) as conn:
        for md_file in sorted(target_dir.glob("*.md")):
            lint_res = lint_file(md_file)
            title = _extract_title(md_file)
            conn.execute(
                """
                INSERT INTO briefings (filename, title, char_count, lint_score, lint_passed, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(filename) DO UPDATE SET
                    title = excluded.title,
                    char_count = excluded.char_count,
                    lint_score = excluded.lint_score,
                    lint_passed = excluded.lint_passed,
                    updated_at = excluded.updated_at
                """,
                (
                    md_file.name,
                    title,
                    lint_res.char_count,
                    lint_res.score,
                    1 if lint_res.passed else 0,
                    now,
                ),
            )
            results.append(
                {
                    "filename": md_file.name,
                    "char_count": lint_res.char_count,
                    "lint_score": lint_res.score,
                    "lint_passed": lint_res.passed,
                }
            )
        conn.commit()
    return results


def list_briefings(db_path: Path = DEFAULT_DB_PATH) -> list[dict]:
    """Return all tracked briefings ordered by lint_score descending."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT filename, title, char_count, lint_score, lint_passed, status, updated_at "
            "FROM briefings ORDER BY lint_score DESC, filename ASC"
        ).fetchall()
        return [dict(r) for r in rows]


def set_status(filename: str, status: str, db_path: Path = DEFAULT_DB_PATH) -> bool:
    """Update the publication status ('draft', 'ready', 'published') of a briefing."""
    if status not in ("draft", "ready", "published"):
        raise ValueError(f"Invalid status: {status}")
    now = datetime.now(timezone.utc).isoformat()
    with get_connection(db_path) as conn:
        cur = conn.execute(
            "UPDATE briefings SET status = ?, updated_at = ? WHERE filename = ?",
            (status, now, filename),
        )
        conn.commit()
        return cur.rowcount > 0


def log_sim_run(
    race: str,
    scenario: str,
    peak_speed_kmh: float | None = None,
    lap_time_s: float | None = None,
    regen_mj: float | None = None,
    notes: str = "",
    db_path: Path = DEFAULT_DB_PATH,
) -> int:
    """Record a simulation run in SQLite and return its row id."""
    now = datetime.now(timezone.utc).isoformat()
    with get_connection(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO sim_runs (race, scenario, peak_speed_kmh, lap_time_s, regen_mj, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (race, scenario, peak_speed_kmh, lap_time_s, regen_mj, notes, now),
        )
        conn.commit()
        return int(cur.lastrowid)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SQLite tracker for briefings and sim runs.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH, help="Path to SQLite DB.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("scan", help="Scan briefings/*.md, lint them, and update DB.")
    sub.add_parser("list", help="List tracked briefings.")

    st = sub.add_parser("set-status", help="Update briefing status.")
    st.add_argument("filename")
    st.add_argument("status", choices=["draft", "ready", "published"])

    args = parser.parse_args(argv)
    if args.cmd == "scan":
        rows = scan_briefings(db_path=args.db)
        print(f"Scanned {len(rows)} briefing(s) into {args.db}")
        return 0
    if args.cmd == "list":
        for row in list_briefings(db_path=args.db):
            flag = "PASS" if row["lint_passed"] else "FAIL"
            print(
                f"[{flag}] {row['filename']} | {row['status']} | "
                f"chars={row['char_count']} | score={row['lint_score']}/100"
            )
        return 0
    if args.cmd == "set-status":
        ok = set_status(args.filename, args.status, db_path=args.db)
        if not ok:
            print(f"Briefing not found: {args.filename}", file=sys.stderr)
            return 1
        print(f"Updated {args.filename} -> {args.status}")
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
