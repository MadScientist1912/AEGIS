import json
import os
import subprocess
import sys

from aegis.config import WORKSPACE
from aegis.jobs import enqueue, drain
from aegis.store import Store


def test_backup_restores_ledger_and_evidence_to_fresh_database(store,settings,tmp_path):
    with store.transaction(WORKSPACE) as tx:
        job=enqueue(tx,"golden_round_trip",{})
    drain(settings.database_url,WORKSPACE,job["id"])
    backup=tmp_path/"backup.zip"
    restore=tmp_path/"restored"
    env=dict(os.environ,AEGIS_DATABASE_URL=settings.database_url,AEGIS_STORAGE_ROOT=str(settings.storage),
             AEGIS_OWNER_SESSION_SECRET=settings.token)
    subprocess.run([sys.executable,"-m","aegis.cli","backup",str(backup)],env=env,check=True,timeout=30,capture_output=True)
    subprocess.run([sys.executable,"-m","aegis.cli","restore",str(backup),str(restore)],env=env,check=True,timeout=30,capture_output=True)
    other=Store(f"sqlite:///{restore/'aegis.db'}")
    with other.transaction(WORKSPACE) as tx:
        result=tx.get("job",job["id"])
        assert result["result"]["cash"]=="10007.40"
        assert len(tx.list("record"))==7
        assert len(tx.list("fill"))==3
    other.close()
