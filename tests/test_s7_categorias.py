"""Semana 7: particiones de equivalencia de la normalización de categorías."""

import pytest

from app.clasificador import _categoria_valida


@pytest.mark.parametrize(
    ("respuesta", "esperado"),
    [
        pytest.param(
            "Inventario", "Inventario", id="catalogo-inventario"
        ),  # A1: válida.
        pytest.param("  vEnTaS  ", "Ventas", id="normaliza-espacios"),  # A2: bordes.
        pytest.param("\tINTERFAZ\n", "Interfaz", id="normaliza-mayusculas"),  # A3.
        pytest.param("Otro", "Otro", id="catalogo-otro"),  # A4: etiqueta corta.
        pytest.param("Otr", None, id="texto-un-caracter-menos"),  # A5: no existe.
        pytest.param("Urgente", None, id="etiqueta-no-permitida"),  # A6.
        pytest.param("", None, id="texto-vacio"),  # A7: longitud cero.
        pytest.param("  ", None, id="solo-espacios"),  # A8: sin contenido.
        pytest.param(None, None, id="valor-nulo"),  # A9: tipo inválido.
        pytest.param(0, None, id="numero-cero"),  # A10: tipo inválido.
        pytest.param(["Inventario"], None, id="lista-no-admitida"),  # A11.
    ],
)
def test_s7_categoria_segun_catalogo(respuesta, esperado):
    """El esperado proviene del catálogo fijo y la normalización documentada."""
    assert _categoria_valida(respuesta) == esperado
