"""Regenerate the implemented API contract; never overwrite the supplied domain specification."""
import json
from pathlib import Path
import tempfile

from aegis.api import create_app
from aegis.config import ROOT, Settings

with tempfile.TemporaryDirectory() as temp:
    storage=Path(temp)
    app=create_app(Settings(f"sqlite:///{storage/'schema.db'}",storage,"contract-generation-only"))
    schema=app.openapi()
    app.state.store.close()
    (ROOT/"contracts/openapi.json").write_text(json.dumps(schema,indent=2),encoding="utf-8")
    print(f"Exported {len(schema['paths'])} implemented routes")
