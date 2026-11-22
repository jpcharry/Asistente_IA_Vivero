"""Semana 7: validación de respuesta HTTP/JSON de la IA opcional."""

import json
from io import BytesIO

import pytest

import app.proveedor_openai as modulo
from app.clasificador import ErrorProveedorIA
from app.proveedor_openai import MAX_BYTES_RESPUESTA, ProveedorOpenAI


def _respuesta(categoria):
    """Construye JSON ficticio con la misma estructura del adaptador."""
    return {
        "output": [
            {
                "type": "message",
                "content": [{"type": "output_text", "text": categoria}],
            }
        ]
    }


@pytest.mark.parametrize(
    ("contenido", "esperado"),
    [
        pytest.param(_respuesta("Inventario"), "Inventario", id="json-valido"),  # C1.
        pytest.param(
            _respuesta("  Ventas  "), "Ventas", id="texto-con-espacios"
        ),  # C2.
        pytest.param(
            {"output": [{"content": [
                {"type": "other", "text": "ignorar"},
                {"type": "output_text", "text": "Interfaz"},
            ]}]}, "Interfaz", id="ignora-tipos-ajenos",
        ),  # C3: content mixto.
    ],
)
def test_s7_proveedor_interpreta_json_valido(monkeypatch, contenido, esperado):
    """El adaptador solo usa fragmentos output_text con contenido no vacío."""
    cuerpo = json.dumps(contenido).encode("utf-8")
    monkeypatch.setattr(modulo, "urlopen", lambda solicitud, timeout: BytesIO(cuerpo))
    assert ProveedorOpenAI("clave-ficticia")("Incidencia sintética") == esperado


@pytest.mark.parametrize(
    ("cuerpo", "error_esperado"),
    [
        pytest.param(b"{no es json}", "Respuesta JSON inválida", id="json-invalido"),
        # C4: formato JSON defectuoso.
        pytest.param(b"{}", "Estructura de respuesta inválida", id="sin-output"),
        # C5: clave obligatoria ausente.
        pytest.param(b'{"output": null}', "Estructura de respuesta inválida",
                     id="output-nulo"),  # C6: estructura no iterable.
        pytest.param(b'{"output": []}', "El proveedor no devolvió texto",
                     id="salida-vacia"),  # C7: sin textos.
        pytest.param(json.dumps(_respuesta("  ")).encode("utf-8"),
                     "El proveedor no devolvió texto", id="texto-en-blanco"),  # C8.
    ],
)
def test_s7_proveedor_rechaza_respuesta_invalida(
    monkeypatch, cuerpo, error_esperado
):
    """Formato o contenido inválido debe producir ErrorProveedorIA exacto."""
    monkeypatch.setattr(modulo, "urlopen", lambda solicitud, timeout: BytesIO(cuerpo))
    with pytest.raises(ErrorProveedorIA, match=error_esperado):
        ProveedorOpenAI("clave-ficticia")("Reporte inventado")


@pytest.mark.parametrize(
    ("tamano", "debe_aceptar"),
    [
        pytest.param(MAX_BYTES_RESPUESTA - 1, True, id="borde-65535"),  # C9.
        pytest.param(MAX_BYTES_RESPUESTA, True, id="limite-65536"),  # C10.
        pytest.param(MAX_BYTES_RESPUESTA + 1, False, id="exceso-65537"),  # C11.
    ],
)
def test_s7_proveedor_limite_bytes(monkeypatch, tamano, debe_aceptar):
    """Borde 65.536: el tamaño se mide en bytes de respuesta HTTP."""
    base = json.dumps(_respuesta("Inventario")).encode("utf-8")
    assert len(base) < tamano
    cuerpo = base + b" " * (tamano - len(base))  # JSON permite espacios finales.
    monkeypatch.setattr(modulo, "urlopen", lambda solicitud, timeout: BytesIO(cuerpo))
    proveedor = ProveedorOpenAI("clave-ficticia")

    if debe_aceptar:
        assert proveedor("Conteo físico del vivero") == "Inventario"
    else:
        with pytest.raises(ErrorProveedorIA, match="demasiado grande"):
            proveedor("Conteo físico del vivero")


@pytest.mark.parametrize("clave", [
    pytest.param("", id="clave-vacia"),  # C12: sin clave.
    pytest.param("   ", id="clave-solo-espacios"),  # C13: sin clave útil.
])
def test_s7_proveedor_exige_clave_no_vacia(clave):
    """No se configura el adaptador sin una clave textual no vacía."""
    with pytest.raises(ValueError, match="Se requiere una clave"):
        ProveedorOpenAI(clave)
