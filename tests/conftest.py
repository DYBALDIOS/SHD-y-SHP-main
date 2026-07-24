"""
Configuración compartida de pytest para NetAdmin API.
Usa base de datos en memoria y desactiva el scheduler durante pruebas.
"""

import os
import tempfile

import pytest

# Configurar entorno ANTES de importar la aplicación
_fd, _db_path = tempfile.mkstemp(suffix=".db")
os.close(_fd)
os.environ["TESTING"] = "1"
os.environ["DATABASE_PATH"] = _db_path

from app.database import init_db, limpiar_tablas_test  # noqa: E402
from app.auth import crear_usuario_admin  # noqa: E402
from app.main import app  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

init_db()
crear_usuario_admin()

client = TestClient(app)


@pytest.fixture
def token():
    """Obtiene un token JWT válido para pruebas autenticadas."""
    respuesta = client.post("/login", json={"username": "admin", "password": "admin123"})
    assert respuesta.status_code == 200
    return respuesta.json()["access_token"]


@pytest.fixture
def auth_headers(token):
    """Headers con Bearer token para endpoints protegidos."""
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(autouse=True)
def limpiar_datos():
    """Limpia dispositivos e historial antes de cada prueba."""
    limpiar_tablas_test()
    yield
    limpiar_tablas_test()
