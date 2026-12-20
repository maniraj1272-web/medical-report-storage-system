"""Automated backup and restore integrity check for local MediBridge SQLite DB."""
from __future__ import annotations

import shutil
import sqlite3
import tempfile
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[1] / "services" / "api" / "medibridge_dev.db"


def verify_backup_restore() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Seeded database not found at {DB_PATH}")

    tmp = Path(tempfile.mkdtemp(prefix="mb_backup_"))
    backup_file = tmp / "medibridge_backup.db"
    restored_file = tmp / "medibridge_restored.db"

    # Online consistent SQLite backup
    src = sqlite3.connect(str(DB_PATH))
    dst = sqlite3.connect(str(backup_file))
    with dst:
        src.backup(dst)
    src.close()
    dst.close()

    shutil.copy2(backup_file, restored_file)

    conn_orig = sqlite3.connect(str(DB_PATH))
    conn_rest = sqlite3.connect(str(restored_file))
    tables = [r[0] for r in conn_orig.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
    assert len(tables) >= 40, f"Expected 40+ tables, got {len(tables)}"
    for tbl in tables:
        c1 = conn_orig.execute(f'SELECT COUNT(*) FROM "{tbl}"').fetchone()[0]
        c2 = conn_rest.execute(f'SELECT COUNT(*) FROM "{tbl}"').fetchone()[0]
        assert c1 == c2, f"Row count mismatch after restore in {tbl}: {c1} != {c2}"
    conn_orig.close()
    conn_rest.close()
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"BACKUP & RESTORE VERIFIED ACROSS {len(tables)} TABLES!")


if __name__ == "__main__":
    verify_backup_restore()
