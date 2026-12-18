"""Allowlisted local upstream component exercises; no trading or provider calls."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import tempfile
from threading import BoundedSemaphore
from uuid import uuid4

from .config import ROOT
from .store import DomainError, now

PROJECT = ROOT.parent
SLOTS = BoundedSemaphore(2)
CATALOG = {
    "TradingAgents": ("Multi-agent research", "LLM provider and entitled research inputs", "Apache-2.0"),
    "OpenBB": ("Market-data provider routing", "Provider credentials and redistribution rights", "Apache-2.0"),
    "qlib": ("Quantitative research and risk evaluation", "Point-in-time datasets and experiment specification", "MIT"),
    "ai-hedge-fund": ("Investment signals and portfolio research", "Model/provider configuration and entitled datasets", "MIT"),
    "freqtrade": ("Crypto backtesting and strategy evaluation", "Historical exchange data and strategy specification", "GPL-3.0"),
    "RD-Agent": ("Hypothesis and experiment research", "Model endpoint, experiment dataset and execution isolation", "MIT"),
    "nautilus_trader": ("Event-driven simulation", "Instrument definitions and historical event data", "LGPL-3.0"),
    "lse-data": ("Cross-asset market-data connector", "LSE provider API key and appropriate data rights", "MIT"),
    "chronos-forecasting": ("Time-series forecasting", "Pinned pretrained model weights and evaluated series", "Apache-2.0"),
    "awesome-systematic-trading": ("Research reference catalogue", "Each linked resource has separate terms and evidence quality", "See upstream; no licence assumed"),
}


def repository(name):
    if name not in CATALOG:
        raise DomainError("UNKNOWN_INTEGRATION", "Choose a registered repository", 404)
    path = (PROJECT / name).resolve()
    if path.parent != PROJECT.resolve():
        raise DomainError("INVALID_REPOSITORY", "Repository must be a direct project child")
    return path


def python_path(name):
    return repository(name) / ("python/.venv" if name == "nautilus_trader" else ".venv") / "Scripts/python.exe"


def provenance(name):
    path = repository(name)
    revision = None
    if path.is_dir():
        try:
            revision = subprocess.run(["git", "-C", str(path), "rev-parse", "HEAD"],
                capture_output=True, text=True, timeout=5, check=True).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            pass
    licence = path / "LICENSE"
    return dict(revision=revision, licence_sha256=sha256(licence.read_bytes()).hexdigest() if licence.is_file() else None)


def catalogue():
    return [dict(id=name, role=role, requirement=requirement, licence=licence,
                 checkout_present=repository(name).is_dir(), environment_present=python_path(name).is_file(),
                 workflow_status="reference_catalogue" if name == "awesome-systematic-trading" else "configuration_required",
                 **provenance(name)) for name, (role, requirement, licence) in CATALOG.items()]


def run_component(name):
    repository(name)  # Reject unregistered paths before any subprocess.
    if not python_path(name).is_file():
        return dict(state="unavailable", reason="Repository environment is missing")
    worker = ROOT / "scripts/integration_component.py"
    with SLOTS, tempfile.TemporaryDirectory(prefix="aegis-component-") as temp:
        # Explicit environment allowlist: no AEGIS, broker, cloud or model secrets inherited.
        env = {k: v for k, v in os.environ.items() if k.upper() in {"SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT"}}
        env.update(PATH=str(python_path(name).parent) + os.pathsep + str(Path(os.environ.get("SYSTEMROOT", "C:/Windows")) / "System32"),
                   HOME=temp, USERPROFILE=temp, APPDATA=temp, LOCALAPPDATA=temp, TEMP=temp, TMP=temp,
                   PYTHONUTF8="1", PYTHONNOUSERSITE="1", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                   HF_HOME=temp, OPENBB_HOME=temp, PREFECT_HOME=temp, NUMBA_CACHE_DIR=temp,
                   DO_NOT_TRACK="1", OPENBB_DO_NOT_TRACK="true", OMP_NUM_THREADS="1")
        try:
            result = subprocess.run([str(python_path(name)), str(worker), name, str(repository(name))],
                cwd=temp, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
        except subprocess.TimeoutExpired:
            return dict(state="failed", reason="Component exceeded the 90-second limit")
        except OSError:
            return dict(state="failed", reason="Could not start the registered environment")
        # Never return raw upstream logs, which may contain local configuration values.
        for line in reversed(result.stdout.splitlines()):
            if line.startswith("AEGIS_RESULT="):
                try:
                    data = json.loads(line.removeprefix("AEGIS_RESULT="))
                    if isinstance(data, dict) and result.returncode == 0:
                        return dict(state="component_verified", result=data)
                except (ValueError, TypeError):
                    break
        return dict(state="failed", reason="Offline component exercise failed; no provider or trading calls were enabled")


def exercise(name):
    version = provenance(name)
    result = run_component(name)
    return dict(id=str(uuid4()), repository=name, created_at=now(), data_mode="synthetic_component_exercise",
                execution="no_orders", workflow_status="configuration_required", **version, **result)
