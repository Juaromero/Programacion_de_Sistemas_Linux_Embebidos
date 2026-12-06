"""GT - Store-and-forward.

Reenvía los reportes pendientes cuando existe una ruta hacia el servidor
central. Si no hay conectividad o no hay endpoint configurado, los reportes
permanecen almacenados localmente sin perderse.
"""

import json
import os
import sqlite3
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

DB_PATH = os.environ.get("GT_DB_PATH", "/opt/gt/data/gt.db")
SYNC_URL = os.environ.get("GT_SYNC_URL", "").strip().rstrip("/")
TIMEOUT = int(os.environ.get("GT_SYNC_TIMEOUT_SECONDS", "8"))
BATCH = int(os.environ.get("GT_SYNC_BATCH", "20"))
MAX_BACKOFF_MINUTES = 60


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout=5000")
    return conn


def payload(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "origin_gateway": row["origin_gateway"],
        "created_at": row["created_at"],
        "category": row["category"],
        "description": row["description"],
        "location": row["location"],
        "priority": row["priority"],
        "reporter_name": row["reporter_name"],
        "status": row["status"],
        "expires_at": row["expires_at"],
    }


def main() -> int:
    uplink = os.environ.get("GT_UPLINK", "mesh").strip().lower()
    if uplink != "http":
        print("gt-sync: GT_UPLINK no es http; la entrega la hace gt-mesh")
        return 0
    if not SYNC_URL:
        print("gt-sync: GT_SYNC_URL no configurado; operacion local")
        return 0

    conn = connect()
    rows = conn.execute(
        """SELECT * FROM reports
           WHERE sync_state IN ('pending', 'failed')
             AND (sync_after IS NULL OR sync_after <= ?)
           ORDER BY created_at LIMIT ?""",
        (utcnow().isoformat(timespec="seconds"), BATCH),
    ).fetchall()

    if not rows:
        print("gt-sync: sin reportes pendientes")
        conn.close()
        return 0

    sent = 0
    for row in rows:
        body = json.dumps(payload(row)).encode("utf-8")
        request = urllib.request.Request(
            f"{SYNC_URL}/api/reports",
            data=body,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "X-GT-Origin": row["origin_gateway"],
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
                remote = json.loads(response.read().decode("utf-8") or "{}")
            conn.execute(
                """UPDATE reports
                   SET sync_state='synced', remote_id=?, confirmed_at=?,
                       last_sync_error=NULL, sync_attempts=sync_attempts+1
                   WHERE id=?""",
                (remote.get("id"), utcnow().isoformat(timespec="seconds"), row["id"]),
            )
            sent += 1
        except (urllib.error.URLError, urllib.error.HTTPError, OSError, ValueError) as error:
            attempts = row["sync_attempts"] + 1
            backoff = min(MAX_BACKOFF_MINUTES, 2 ** min(attempts, 6))
            retry_at = (utcnow() + timedelta(minutes=backoff)).isoformat(timespec="seconds")
            conn.execute(
                """UPDATE reports
                   SET sync_state='failed', sync_attempts=?,
                       last_sync_error=?, sync_after=?
                   WHERE id=?""",
                (attempts, str(error)[:300], retry_at, row["id"]),
            )
            print(f"gt-sync: {row['id']} fallo: {error}", file=sys.stderr)

    conn.commit()
    conn.close()
    print(f"gt-sync: {sent}/{len(rows)} reportes sincronizados")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
