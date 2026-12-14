"""Application factory and local entry point compatibility tests."""
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

from fastapi.testclient import TestClient

from nova.app_factory import create_app
from nova.__main__ import build_service
from nova.repository import InMemoryStateRepository


def test_factory_import_does_not_initialize_sqlite(tmp_path):
    root = Path(__file__).resolve().parents[1]
    db_path = tmp_path / "unexpected.sqlite3"
    env = dict(os.environ, NOVA_DB_PATH=str(db_path))
    result = subprocess.run(
        [sys.executable, "-c", "import nova.app_factory"],
        cwd=root, env=env, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    assert not db_path.exists()


def test_local_entry_point_preserves_compatibility(tmp_path):
    root = Path(__file__).resolve().parents[1]
    db_path = tmp_path / "local.sqlite3"
    env = dict(os.environ, NOVA_DB_PATH=str(db_path))
    result = subprocess.run(
        [sys.executable, "-c",
         "from nova.api import app, create_app; "
         "from nova.app_factory import create_app as factory; "
         "from fastapi.testclient import TestClient; "
         "assert create_app is factory; "
         "assert TestClient(app).get('/health').json() == {'status': 'ok'}"],
        cwd=root, env=env, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    assert db_path.exists()


def test_factory_uses_injected_service_without_default_initialization():
    service = build_service(demo=True, repository=InMemoryStateRepository())
    with patch("nova.app_factory.build_service") as default_builder:
        app = create_app(service)
        default_builder.assert_not_called()
    assert app.state.workflow_service is service
    assert TestClient(app).get("/health").json() == {"status": "ok"}
