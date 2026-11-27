"""Verificación del modelo local del vivero (sin acceso a OpenAI)."""

import re

import pytest
from fastapi.testclient import TestClient

from app.clasificador_local import ClasificadorLocal, clasificar_local
from app.web import crear_app


@pytest.mark.parametrize(
    ("descripcion", "categoria"),
    [
        # Diferencia entre inventario físico y registrado.
        ("El sistema registra 60 plantas pero físicamente solo hay 48", "Inventario"),
        # Lote con unidades faltantes.
        ("Faltan unidades del lote de cactus en la bodega", "Inventario"),
        # Venta que no se puede finalizar.
        ("No puedo finalizar la venta de cinco bultos de abono", "Ventas"),
        # Pago rechazado.
        ("La caja no confirma el pago de una compra de rosas", "Ventas"),
        # Interfaz que no carga.
        ("No carga la pantalla y el botón de editar no funciona", "Interfaz"),
        # Falla de presentación del formulario.
        ("La vista del formulario se desordena en el celular", "Interfaz"),
        # Situación ajena al software.
        ("La manguera de riego tiene una fuga de agua", "Otro"),
        # Texto sin vocabulario conocido.
        ("Ballenas y galaxias", "Otro"),
    ],
)
def test_modelo_predice_categoria_con_datos_sinteticos(descripcion, categoria):
    assert clasificar_local(descripcion) == categoria


@pytest.mark.parametrize("descripcion", ["", "   ", "x" * 501])
def test_modelo_rechaza_texto_fuera_de_rango(descripcion):
    with pytest.raises(ValueError, match="1 y 500"):
        ClasificadorLocal()(descripcion)


def test_clasificacion_sin_clave_guarda_modelo_realmente_usado(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    app = crear_app(ruta_bd=tmp_path / "incidencias.sqlite3")

    def prohibir_openai():
        raise AssertionError("No se debe consultar OpenAI en modo local")

    app.state.crear_proveedor = prohibir_openai
    with TestClient(app) as client:
        pagina = client.get("/incidencias/nueva")
        token = re.search(r'name="csrf_token" value="([^"]+)"', pagina.text)
        assert token is not None
        datos = {
            "csrf_token": token.group(1),
            "producto": "Rosa roja",
            "descripcion": "El sistema registra 60 plantas pero solo hay 48",
        }
        creado = client.post("/incidencias", data=datos, follow_redirects=False)
        assert creado.status_code == 303
        detalle = client.get("/incidencias/1")
        assert "Clasificar localmente (gratis)" in detalle.text

        respuesta = client.post(
            "/incidencias/1/clasificar-local",
            data={"csrf_token": token.group(1)},
            follow_redirects=False,
        )
        assert respuesta.status_code == 303
        guardada = app.state.almacen.obtener(1)
        assert guardada["categoria_sugerida"] == "Inventario"
        assert guardada["estado"] == "PENDIENTE_REVISION"
        assert guardada["modelo_ia"] == "Naive Bayes local (datos sintéticos)"
        assert "Sugerida por Naive Bayes local" in client.get(
            "/incidencias/1"
        ).text


def test_web_local_rechaza_peticion_sin_csrf(tmp_path):
    app = crear_app(ruta_bd=tmp_path / "prueba.sqlite3")
    incidencia = app.state.almacen.crear("Abono", "No se registra el pago")
    with TestClient(app) as client:
        respuesta = client.post(
            f"/incidencias/{incidencia['id']}/clasificar-local",
            data={"csrf_token": "incorrecto"},
        )
        assert respuesta.status_code == 403
        assert app.state.almacen.obtener(incidencia["id"])[
            "categoria_sugerida"
        ] is None


def test_web_local_no_reclasifica_una_incidencia_validada(tmp_path):
    app = crear_app(ruta_bd=tmp_path / "prueba.sqlite3")
    incidencia = app.state.almacen.crear("Orquídea", "No carga la pantalla")
    app.state.almacen.validar_categoria(incidencia["id"], "Interfaz")
    with TestClient(app) as client:
        html = client.get(f"/incidencias/{incidencia['id']}").text
        token = re.search(r'name="csrf_token" value="([^"]+)"', html)
        assert token is not None
        respuesta = client.post(
            f"/incidencias/{incidencia['id']}/clasificar-local",
            data={"csrf_token": token.group(1)},
            follow_redirects=False,
        )
        assert respuesta.status_code == 303
        guardada = app.state.almacen.obtener(incidencia["id"])
        assert guardada["categoria_final"] == "Interfaz"
        assert guardada["categoria_sugerida"] is None
