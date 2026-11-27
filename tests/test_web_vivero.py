"""Pruebas de la extensión web: SQLite, CRUD, CSRF y clasificación simulada.

El adaptador de OpenAI real permanece sin llamadas de red en estas pruebas.
"""

import re

import pytest
from fastapi.testclient import TestClient

from app.almacen_sqlite import (
    AlmacenIncidencias,
    IncidenciaNoEncontrada,
    ValidacionIncidencia,
)
from app.web import crear_app


@pytest.fixture
def almacen(tmp_path):
    return AlmacenIncidencias(tmp_path / "db.sqlite3")


@pytest.fixture
def cliente(tmp_path):
    app = crear_app(
        ruta_bd=tmp_path / "web.sqlite3",
        crear_proveedor=lambda: (lambda descripcion: "Inventario"),
    )
    with TestClient(app) as client:
        yield client, app.state.almacen


def _token(client, url="/incidencias/nueva"):
    resp = client.get(url)
    assert resp.status_code == 200
    coincidencia = re.search(r'name="csrf_token" value="([^"]+)"', resp.text)
    assert coincidencia is not None
    return coincidencia.group(1)


def _crear_web(client, producto="Rosa roja", descripcion="Faltan 12 plantas"):
    token = _token(client)
    return client.post(
        "/incidencias",
        data={
            "csrf_token": token,
            "producto": producto,
            "descripcion": descripcion,
        },
        follow_redirects=False,
    )


def test_almacen_crud_y_borrado_logico(almacen):
    incidencia = almacen.crear("Rosa roja", "Inventario físico diferente")
    assert incidencia["codigo"] == "INC-00001"
    assert incidencia["estado"] == "PENDIENTE_REVISION"
    assert len(almacen.listar()) == 1

    editada = almacen.actualizar(incidencia["id"], "Rosa blanca", "Nuevo reporte")
    assert editada["producto"] == "Rosa blanca"
    assert editada["descripcion"] == "Nuevo reporte"

    almacen.archivar(incidencia["id"])
    assert almacen.listar() == []
    assert len(almacen.listar(archivadas=True)) == 1
    with pytest.raises(IncidenciaNoEncontrada):
        almacen.obtener(incidencia["id"])
    almacen.restaurar(incidencia["id"])
    assert len(almacen.listar()) == 1


@pytest.mark.parametrize("descripcion", ["", "  ", "a" * 501])
def test_almacen_rechaza_descripcion_invalida(almacen, descripcion):
    with pytest.raises(ValidacionIncidencia):
        almacen.crear("Matera", descripcion)


def test_almacen_invalida_sugerencia_al_editar_texto(almacen):
    incidente = almacen.crear("Clavel", "La cantidad no coincide")
    id_ = incidente["id"]
    almacen.guardar_sugerencia(id_, "Inventario", "modelo-ejemplo")
    almacen.validar_categoria(id_, "Inventario")
    editada = almacen.actualizar(id_, "Clavel", "Se daña el formulario")
    assert editada["categoria_sugerida"] is None
    assert editada["categoria_final"] is None
    assert editada["estado"] == "PENDIENTE_REVISION"


def test_almacen_preserva_clasificacion_si_solo_cambia_producto(almacen):
    incidente = almacen.crear("Cactus", "No carga el formulario")
    almacen.guardar_sugerencia(incidente["id"], "Interfaz", "modelo-demo")
    editada = almacen.actualizar(
        incidente["id"], "Cactus redondo", "No carga el formulario"
    )
    assert editada["categoria_sugerida"] == "Interfaz"


def test_almacen_rechaza_categoria_desconocida(almacen):
    incidente = almacen.crear("Sustrato", "No se pueden registrar ventas")
    with pytest.raises(ValidacionIncidencia):
        almacen.guardar_sugerencia(incidente["id"], "Urgente", "modelo-demo")
    with pytest.raises(ValidacionIncidencia):
        almacen.validar_categoria(incidente["id"], "Urgente")


def test_web_crear_consultar_y_filtrar(cliente):
    client, repo = cliente
    respuesta = _crear_web(client)
    assert respuesta.status_code == 303
    assert respuesta.headers["location"] == "/incidencias/1"
    detalle = client.get("/incidencias/1")
    assert "Faltan 12 plantas" in detalle.text
    assert "INC-00001" in detalle.text
    assert len(repo.listar()) == 1
    assert "Rosa roja" in client.get("/?buscar=Rosa").text
    assert "Rosa roja" not in client.get("/?buscar=Orquídea").text


def test_web_clasificar_con_proveedor_inyectado_y_validar(cliente):
    client, repo = cliente
    _crear_web(client)
    token = _token(client, "/incidencias/1")
    respuesta = client.post(
        "/incidencias/1/clasificar",
        data={"csrf_token": token},
        follow_redirects=False,
    )
    assert respuesta.status_code == 303
    assert repo.obtener(1)["categoria_sugerida"] == "Inventario"
    assert repo.obtener(1)["estado"] == "PENDIENTE_REVISION"
    respuesta = client.post(
        "/incidencias/1/validar",
        data={"csrf_token": token, "categoria": "Ventas"},
        follow_redirects=False,
    )
    assert respuesta.status_code == 303
    assert repo.obtener(1)["categoria_final"] == "Ventas"
    assert repo.obtener(1)["estado"] == "VALIDADA"


def test_web_editar_invalida_sugerencia(cliente):
    client, repo = cliente
    _crear_web(client)
    token = _token(client, "/incidencias/1")
    client.post("/incidencias/1/clasificar", data={"csrf_token": token})
    assert repo.obtener(1)["categoria_sugerida"] == "Inventario"
    resp = client.post(
        "/incidencias/1/editar",
        data={
            "csrf_token": token,
            "producto": "Rosa roja",
            "descripcion": "Otra incidencia del sistema",
        },
        follow_redirects=False,
    )
    assert resp.status_code == 303
    assert repo.obtener(1)["categoria_sugerida"] is None


def test_web_archivar_restaurar(cliente):
    client, repo = cliente
    _crear_web(client)
    token = _token(client, "/incidencias/1")
    resp = client.post(
        "/incidencias/1/archivar",
        data={"csrf_token": token},
        follow_redirects=False,
    )
    assert resp.status_code == 303
    assert len(repo.listar()) == 0
    assert "INC-00001" in client.get("/archivadas").text
    resp = client.post(
        "/incidencias/1/restaurar",
        data={"csrf_token": token},
        follow_redirects=False,
    )
    assert resp.status_code == 303
    assert len(repo.listar()) == 1


def test_web_bloquea_post_sin_csrf(cliente):
    client, repo = cliente
    respuesta = client.post(
        "/incidencias",
        data={"csrf_token": "falso", "producto": "Cactus", "descripcion": "Falta"},
    )
    assert respuesta.status_code == 403
    assert repo.listar() == []


def test_web_no_envia_texto_sin_clave_y_no_inventa_categoria(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    app = crear_app(ruta_bd=tmp_path / "sin_clave.sqlite3")
    with TestClient(app) as client:
        _crear_web(client)
        token = _token(client, "/incidencias/1")
        respuesta = client.post(
            "/incidencias/1/clasificar",
            data={"csrf_token": token},
            follow_redirects=True,
        )
        assert respuesta.status_code == 200
        assert "Configura OPENAI_API_KEY" in respuesta.text
        assert app.state.almacen.obtener(1)["categoria_sugerida"] is None


def test_web_texto_html_se_muestra_escapado(cliente):
    client, _ = cliente
    _crear_web(client, "<script>alert(1)</script>", "No coincide el conteo")
    html = client.get("/incidencias/1").text
    assert "&lt;script&gt;" in html
    assert "<script>alert(1)</script>" not in html


def test_web_inyeccion_sql_se_trata_como_texto(cliente):
    client, repo = cliente
    _crear_web(client, "Rosa'); DROP TABLE incidencias; --", "Reporte sintético")
    assert len(repo.listar()) == 1
    assert len(repo.listar(buscar="DROP TABLE")) == 1


def test_web_integracion_real_del_adaptador_con_http_simulado(tmp_path, monkeypatch):
    """La ruta web utiliza ProveedorOpenAI, no un clasificador por palabras."""
    import json
    from io import BytesIO

    import app.proveedor_openai as modulo

    solicitudes = []

    def respuesta_controlada(solicitud, timeout):
        solicitudes.append(solicitud)
        cuerpo = {
            "output": [
                {
                    "type": "message",
                    "content": [{"type": "output_text", "text": "  Inventario  "}],
                }
            ]
        }
        return BytesIO(json.dumps(cuerpo).encode("utf-8"))

    monkeypatch.setenv("OPENAI_API_KEY", "clave-solo-para-test")
    monkeypatch.setenv("OPENAI_MODEL", "modelo-test")
    monkeypatch.setattr(modulo, "urlopen", respuesta_controlada)
    app = crear_app(ruta_bd=tmp_path / "integracion.sqlite3")
    with TestClient(app) as client:
        _crear_web(client)
        token = _token(client, "/incidencias/1")
        res = client.post(
            "/incidencias/1/clasificar",
            data={"csrf_token": token},
            follow_redirects=False,
        )
        assert res.status_code == 303
        guardada = app.state.almacen.obtener(1)
        assert guardada["categoria_sugerida"] == "Inventario"
        assert guardada["modelo_ia"] == "modelo-test"
        assert guardada["estado"] == "PENDIENTE_REVISION"
        assert len(solicitudes) == 1
        assert solicitudes[0].full_url == "https://api.openai.com/v1/responses"
        assert json.loads(solicitudes[0].data)["model"] == "modelo-test"
        assert json.loads(solicitudes[0].data)["store"] is False
