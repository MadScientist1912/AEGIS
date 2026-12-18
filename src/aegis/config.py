from dataclasses import dataclass, field
from pathlib import Path
import os

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = "741e2023-6ae6-5d81-ac12-5de0525fb5e9"


@dataclass(frozen=True)
class Settings:
    database_url: str
    storage: Path
    token: str
    profile: str = "fixture"
    broker_enabled: bool = False
    feed: str = "sip"
    brain_enabled: bool = False
    paper_enabled: bool = False
    company_rates_token: str = field(default="", repr=False)
    company_credit_token: str = field(default="", repr=False)

    def __post_init__(self):
        tokens = [s for s in (self.token, self.company_rates_token, self.company_credit_token) if s]
        if len(tokens) != len(set(tokens)):
            raise ValueError("Owner, Rates and Credit credentials must be distinct")

    @classmethod
    def load(cls):
        load_dotenv(ROOT / ".env", override=False)
        if os.getenv("AEGIS_DEPLOYMENT_PROFILE", "fixture") != "fixture":
            raise ValueError("This local build supports the fixture deployment profile. Institutional deployment requires the private runtime and gateway controls.")
        storage = Path(os.getenv("AEGIS_STORAGE_ROOT") or str(ROOT / "var")).resolve()
        storage.mkdir(parents=True, exist_ok=True)
        token_path = storage / "owner-token"
        token = os.getenv("AEGIS_OWNER_SESSION_SECRET", "")
        if not token:
            if not token_path.exists():
                import secrets
                token_path.write_text(secrets.token_urlsafe(40), encoding="utf-8")
                token_path.chmod(0o600)
            token = token_path.read_text(encoding="utf-8").strip()
        profile=os.getenv("AEGIS_PROFILE", "fixture")
        if profile not in {"fixture","local"}:
            raise ValueError("This build supports fixture/local loopback profiles; hosted authentication is not implemented")
        return cls(
            os.getenv("AEGIS_DATABASE_URL") or f"sqlite:///{storage / 'aegis.db'}",
            storage, token, profile,
            os.getenv("AEGIS_BROKER_PAPER_ENABLED", "false").lower() == "true",
            os.getenv("AEGIS_MARKET_FEED", "sip"),
            os.getenv("AEGIS_BRAIN_INGESTION_ENABLED", "false").lower() == "true",
            os.getenv("AEGIS_PAPER_SCHEDULER_ENABLED", "true").lower() == "true",
            os.getenv("AEGIS_COMPANY_RATES_TOKEN", ""),
            os.getenv("AEGIS_COMPANY_CREDIT_TOKEN", ""),
        )
