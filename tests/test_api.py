"""
Pruebas unitarias para NetAdmin API usando pytest + TestClient de FastAPI.
Ejecutar con: pytest -v
"""

import pytest


def test_raiz():
    from tests.conftest import client
    respuesta = client.get("/")
    assert respuesta.status_code == 200
    assert respuesta.json()["mensaje"] == "NetAdmin API funcionando correctamente"


def test_login_exitoso():
    from tests.conftest import client
    respuesta = client.post("/login", json={"username": "admin", "password": "admin123"})
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert "access_token" in datos
    assert datos["token_type"] == "bearer"


def test_login_fallido():
    from tests.conftest import client
    respuesta = client.post("/login", json={"username": "admin", "password": "incorrecta"})
    assert respuesta.status_code == 401


def test_crear_dispositivo(auth_headers):
    from tests.conftest import client
    payload = {
        "ip": "192.168.1.1",
        "hostname": "router-principal",
        "mac": "00:11:22:33:44:55",
        "tipo": "router",
        "sistema": "Cisco IOS",
        "estado": "activo",
    }
    respuesta = client.post("/dispositivos", json=payload, headers=auth_headers)
    assert respuesta.status_code == 201
    assert respuesta.json()["dispositivo"]["ip"] == "192.168.1.1"


def test_crear_dispositivo_sin_auth():
    from tests.conftest import client
    respuesta = client.post("/dispositivos", json={"ip": "192.168.1.1"})
    assert respuesta.status_code == 401


def test_crear_dispositivo_duplicado(auth_headers):
    from tests.conftest import client
    payload = {"ip": "192.168.1.1"}
    client.post("/dispositivos", json=payload, headers=auth_headers)
    respuesta = client.post("/dispositivos", json=payload, headers=auth_headers)
    assert respuesta.status_code == 400


def test_listar_dispositivos(auth_headers):
    from tests.conftest import client
    client.post("/dispositivos", json={"ip": "192.168.1.2"}, headers=auth_headers)
    respuesta = client.get("/dispositivos")
    assert respuesta.status_code == 200
    assert len(respuesta.json()) == 1


def test_obtener_dispositivo_existente(auth_headers):
    from tests.conftest import client
    client.post("/dispositivos", json={"ip": "192.168.1.3"}, headers=auth_headers)
    respuesta = client.get("/dispositivos/192.168.1.3")
    assert respuesta.status_code == 200
    assert respuesta.json()["ip"] == "192.168.1.3"


def test_obtener_dispositivo_inexistente():
    from tests.conftest import client
    respuesta = client.get("/dispositivos/10.0.0.99")
    assert respuesta.status_code == 404


def test_actualizar_dispositivo(auth_headers):
    from tests.conftest import client
    client.post("/dispositivos", json={"ip": "192.168.1.4", "tipo": "desconocido"}, headers=auth_headers)
    respuesta = client.put("/dispositivos/192.168.1.4", json={"tipo": "switch"}, headers=auth_headers)
    assert respuesta.status_code == 200
    assert respuesta.json()["dispositivo"]["tipo"] == "switch"


def test_actualizar_dispositivo_inexistente(auth_headers):
    from tests.conftest import client
    respuesta = client.put("/dispositivos/10.0.0.99", json={"tipo": "switch"}, headers=auth_headers)
    assert respuesta.status_code == 404


def test_eliminar_dispositivo(auth_headers):
    from tests.conftest import client
    client.post("/dispositivos", json={"ip": "192.168.1.5"}, headers=auth_headers)
    respuesta = client.delete("/dispositivos/192.168.1.5", headers=auth_headers)
    assert respuesta.status_code == 200

    respuesta_verificacion = client.get("/dispositivos/192.168.1.5")
    assert respuesta_verificacion.status_code == 404


def test_eliminar_dispositivo_inexistente(auth_headers):
    from tests.conftest import client
    respuesta = client.delete("/dispositivos/10.0.0.99", headers=auth_headers)
    assert respuesta.status_code == 404


def test_exportar_inventario(auth_headers):
    from tests.conftest import client
    client.post("/dispositivos", json={"ip": "192.168.1.6"}, headers=auth_headers)
    respuesta = client.get("/exportar", headers=auth_headers)
    assert respuesta.status_code == 200
    assert respuesta.json()["formatos"] == ["JSON", "YAML", "XML"]


def test_historial(auth_headers):
    from tests.conftest import client
    client.post("/dispositivos", json={"ip": "192.168.1.7"}, headers=auth_headers)
    respuesta = client.get("/historial", headers=auth_headers)
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["total"] >= 1
    assert any(e["accion"] in ("alta", "modificacion") for e in datos["eventos"])


def test_estado_incluye_historial():
    from tests.conftest import client
    respuesta = client.get("/estado")
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert "estado_red" in datos
    assert "historial_reciente" in datos


def test_comparar_configuracion(auth_headers):
    from tests.conftest import client
    respuesta = client.get("/comparar/router-test", headers=auth_headers)
    assert respuesta.status_code == 200
    assert "agregadas" in respuesta.json()


def test_reporte_pdf(auth_headers):
    from tests.conftest import client
    respuesta = client.get("/reporte/pdf", headers=auth_headers)
    assert respuesta.status_code == 200
    assert respuesta.headers["content-type"] == "application/pdf"
