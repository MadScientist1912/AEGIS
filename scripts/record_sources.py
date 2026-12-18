"""Record reproducible first-party source provenance, excluding runtime data and secrets."""
from hashlib import sha256
import json

from aegis.config import ROOT

files = set()
for folder in ["src", "apps/web/app", "apps/web/lib", "tests", "scripts", "infra", "migrations"]:
    files.update(p for p in (ROOT / folder).rglob("*") if p.is_file() and p.suffix in {".py", ".ts", ".tsx", ".css", ".yaml", ".md"})
files.update(ROOT.glob("*.ps1"))
files.update(p for p in (ROOT / "apps/web/public").iterdir() if p.is_file() and p.suffix in {".webp", ".svg", ".png"})
files.update((ROOT / "config").glob("*.json"))
files.update(ROOT / name for name in ["pyproject.toml", "requirements.lock", "apps/web/package.json", "apps/web/package-lock.json", "apps/web/next.config.ts", "contracts/openapi.json"])
hashes = {p.relative_to(ROOT).as_posix():sha256(p.read_bytes()).hexdigest() for p in sorted(files)}
serialized = json.dumps(hashes, sort_keys=True, separators=(",", ":"))
manifest = dict(algorithm="sha256", hash_input="UTF-8 sorted compact JSON files mapping", files=hashes,
                source_hash=sha256(serialized.encode()).hexdigest())
(ROOT / "var/source-manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
print(json.dumps(dict(files=len(hashes), source_hash=manifest["source_hash"])))
