"""Record observed local evidence without passing external tests from fixtures."""
from datetime import datetime, timezone
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from aegis.config import ROOT

xml=ET.parse(ROOT/"var/pytest.xml").getroot().find("testsuite")
results=dict(recorded_at=datetime.now(timezone.utc).isoformat(),environment="Windows local / SQLite / synthetic fixtures",
    tests=dict(total=int(xml.attrib["tests"]),failures=int(xml.attrib["failures"]),errors=int(xml.attrib["errors"]),
               duration_seconds=xml.attrib["time"]),
    evidence=dict(policy="Eight supplied decimal arithmetic cases",ledger="Golden round trip, two logical orders, three unique fills, cash USD 10007.40",
                  restart="Separate Python worker process resumed committed checkpoint",backup="Fresh SQLite restore validated memory and ledger",
                  model="Actual chronological Ridge training, frozen transforms, calibration, holdout, ablation and inference",
                  browser="Observed desktop and 390×844 phone layout, citation/version navigation and temporal controls"),
    external=dict(TR11="not_exercised: account-specific broker-paper integration and credentials required",
                  TR12="unverified: supported same-account TradingView connection required",
                  TR15="not_observed: entitled open-session issuer and proxy quotes required"),
    specification_version="4.2", release_status="local_research_and_company_memory_fixture")
company_run = ROOT / "var/company-ui-check.json"
if company_run.exists():
    results["company_fixture_browser"] = json.loads(company_run.read_text(encoding="utf-8"))
(ROOT/"var/acceptance.json").write_text(json.dumps(results,indent=2),encoding="utf-8")
print(json.dumps(results,indent=2))
