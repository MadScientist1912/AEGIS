"""Reconcile an older company fixture backup against its current local source journal."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3

from sqlalchemy.engine import make_url

from .company_memory import TENANT
from .store import Store


def current_authority(database_url):
    url = make_url(database_url)
    if url.get_backend_name() != "sqlite" or not url.database:
        return None
    path = Path(url.database).resolve()
    if not path.is_file():
        return None
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as connection:
        connection.execute("BEGIN")
        if not connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='objects'").fetchone():
            return None
        rows = connection.execute("SELECT kind,id,body FROM objects WHERE workspace=? AND kind IN (?,?,?)",
                                  (TENANT, "control", "collection", "journal"))
        return {(kind, key): json.loads(body) for kind, key, body in rows}


def reconcile_restored(target, authoritative_url):
    restored = Store(f"sqlite:///{target}")
    try:
        with restored.transaction(TENANT) as tx:
            state = tx.get("control", "archive", False)
            if not state:
                return "no_company_archive"
            try:
                authority = current_authority(authoritative_url) or {}
            except (sqlite3.Error, OSError, ValueError):
                authority = {}
            current = authority.get(("control", "archive"), {})
            trusted = (state.get("installation_id") and current.get("installation_id") == state["installation_id"]
                       and current.get("head", -1) >= state["head"] and not current.get("reconciliation_required")
                       and current.get("archive_hash") == state["archive_hash"])
            sources = tx.list("collection")
            if trusted:
                trusted = (all(authority.get(("journal", row["id"])) == row for row in tx.list("journal"))
                           and all(("journal", str(seq)) in authority for seq in range(state["head"] + 1, current["head"] + 1))
                           and all(("collection", s["id"]) in authority for s in sources))
            for source in sources:
                live = authority.get(("collection", source["id"]))
                source["acl_current"] = bool(trusted and live and live.get("acl_current", True))
                if source["acl_current"]:
                    for field in ("read", "model", "train", "export", "removed", "revision", "boundary"):
                        source[field] = live[field]
                tx.put("collection", source)
            if trusted:
                for seq in range(state["head"] + 1, current["head"] + 1):
                    tx.put("journal", authority["journal", str(seq)], immutable=True)
                state.update(head=current["head"], access_epoch=current["access_epoch"])
                amendment = authority.get(("control", "amendment"))
                if amendment:
                    tx.put("control", amendment, immutable=True)
            state["reconciliation_required"] = not bool(trusted)
            tx.put("control", state)
            return "current_rights_reapplied" if trusted else "access_withheld_pending_authority"
    finally:
        restored.close()
