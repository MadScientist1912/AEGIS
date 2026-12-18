"""Exercise registered upstream components through AEGIS's persistent worker."""
import argparse
import json

from aegis.config import Settings, WORKSPACE
from aegis.integrations import CATALOG
from aegis.jobs import drain, enqueue
from aegis.store import Store

parser = argparse.ArgumentParser()
parser.add_argument("repositories", nargs="*", choices=list(CATALOG))
args = parser.parse_args()
settings = Settings.load()
store = Store(settings.database_url)
try:
    for name in args.repositories or CATALOG:
        with store.transaction(WORKSPACE) as tx:
            job = enqueue(tx, "integration_component", {"repository":name, "budget":{"max_wall_seconds":300}})
        result = drain(settings.database_url, WORKSPACE, job["id"])
        print(json.dumps(dict(repository=name, job_id=job["id"], state=result["state"])), flush=True)
finally:
    store.close()
