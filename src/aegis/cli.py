import argparse
import asyncio
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import sqlite3
import sys
import tempfile
import time
import zipfile
from contextlib import closing

from . import __version__
from .config import ROOT, WORKSPACE, Settings
from .fixtures import bootstrap
from .jobs import drain, enqueue, tick
from .store import SCHEMA_VERSION, Store, now


def main():
    parser = argparse.ArgumentParser(prog="aegis")
    commands = parser.add_subparsers(dest="command", required=True)
    serve = commands.add_parser("serve")
    serve.add_argument("--port", type=int, default=8765)
    commands.add_parser("doctor")
    commands.add_parser("golden")
    commands.add_parser("train-fixture")
    commands.add_parser("brain-refresh")
    commands.add_parser("paper-daily")
    worker = commands.add_parser("worker")
    worker.add_argument("--once", action="store_true")
    market = commands.add_parser("stream")
    market.add_argument("--feed", choices=["iex", "sip"], required=True)
    market.add_argument("--source-id", required=True)
    market.add_argument("--symbols", nargs="+", default=["AAPL", "SPY"])
    backup = commands.add_parser("backup")
    backup.add_argument("output")
    restore = commands.add_parser("restore")
    restore.add_argument("archive")
    restore.add_argument("target")
    args = parser.parse_args()
    settings = Settings.load()
    if args.command == "serve":
        import uvicorn
        uvicorn.run("aegis.api:create_app", host="127.0.0.1", port=args.port, factory=True, log_level="info")
        return
    if args.command == "restore":
        target = Path(args.target).resolve()
        if target.exists() and any(target.iterdir()):
            raise SystemExit("Restore requires an empty target directory")
        target.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(args.archive) as z:
            manifest = json.loads(z.read("manifest.json"))
            for name, expected in manifest["files"].items():
                destination = (target / name).resolve()
                if not destination.is_relative_to(target) or name == "owner-token":
                    raise SystemExit("Invalid backup member")
                content = z.read(name)
                if sha256(content).hexdigest() != expected:
                    raise SystemExit("Backup integrity verification failed")
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(content)
        from .company_restore import reconcile_restored
        company_status = reconcile_restored(target / "aegis.db", settings.database_url)
        print(json.dumps(dict(restored=str(target), files=len(manifest["files"]), company_memory=company_status)))
        return
    store = Store(settings.database_url)
    bootstrap(store)
    try:
        if args.command == "doctor":
            print(json.dumps(dict(version=__version__, specification_version="4.2", python=sys.version.split()[0], os=platform.platform(),
                cpu_count=os.cpu_count(), database=store.engine.dialect.name, storage=str(settings.storage),
                profile=settings.profile, broker="disabled" if not settings.broker_enabled else "requires_preflight",
                market_feed=settings.feed, market_credentials_present=bool(os.getenv("APCA_API_KEY_ID") and os.getenv("APCA_API_SECRET_KEY")),
                owner_token_file=str(settings.storage / "owner-token"), live_execution="disabled"), indent=2))
        elif args.command == "paper-daily":
            from .paper_trial import run_due
            print(json.dumps(run_due(settings),indent=2))
        elif args.command == "brain-refresh":
            with store.transaction(WORKSPACE) as tx:
                job=enqueue(tx,"brain_ingest",{})
            print(json.dumps(drain(settings.database_url,WORKSPACE,job["id"],storage=settings.storage),indent=2))
        elif args.command in {"golden", "train-fixture"}:
            with store.transaction(WORKSPACE) as tx:
                job = enqueue(tx, "golden_round_trip" if args.command == "golden" else "experiment", {"fixture": True})
            print(json.dumps(drain(settings.database_url, WORKSPACE, job["id"]), indent=2))
        elif args.command == "worker":
            while True:
                tick(store, WORKSPACE)
                if args.once:
                    break
                time.sleep(1)
        elif args.command == "stream":
            from .market import stream_quotes
            asyncio.run(stream_quotes(store, WORKSPACE, args.source_id, args.feed, set(args.symbols)))
        elif args.command == "backup":
            if store.engine.dialect.name != "sqlite":
                raise SystemExit("Use pg_dump plus the object manifest for the PostgreSQL profile; see the runbook")
            with tempfile.TemporaryDirectory() as tmp:
                snapshot = Path(tmp) / "aegis.db"
                with closing(sqlite3.connect(store.engine.url.database)) as source, closing(sqlite3.connect(snapshot)) as dest:
                    source.backup(dest)
                files = {"aegis.db": snapshot.read_bytes()}
                capture_root = settings.storage / "objects"
                if capture_root.exists():
                    files.update({str(p.relative_to(settings.storage)).replace("\\", "/"): p.read_bytes()
                                  for p in capture_root.rglob("*") if p.is_file()})
                manifest = dict(created_at=now(), schema=SCHEMA_VERSION, files={k:sha256(v).hexdigest() for k,v in files.items()})
                with zipfile.ZipFile(args.output, "w", zipfile.ZIP_DEFLATED) as z:
                    for name, content in files.items():
                        z.writestr(name, content)
                    z.writestr("manifest.json", json.dumps(manifest))
                print(json.dumps(dict(backup=str(Path(args.output).resolve()), files=len(files), encrypted=False)))
    finally:
        store.close()


if __name__ == "__main__":
    main()
