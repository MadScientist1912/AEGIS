from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from aegis.api import create_app
from aegis.config import Settings, WORKSPACE
from aegis.fixtures import bootstrap
from aegis.store import Store


@pytest.fixture
def settings(tmp_path):
    return Settings(f"sqlite:///{tmp_path / 'test.db'}", tmp_path, "test-owner-session-secret")


@pytest.fixture
def store(settings):
    store = Store(settings.database_url)
    bootstrap(store)
    yield store
    store.close()


@pytest.fixture
def client(settings):
    app = create_app(settings)
    with TestClient(app) as client:
        client.headers["Authorization"] = "Bearer " + settings.token
        yield client
