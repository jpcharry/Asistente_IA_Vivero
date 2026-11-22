"""Semana 7: particiones, límites y tabla de decisión de la HU-03."""

import pytest

from app.clasificador import (
    ErrorProveedorIA,
    Incidencia,
    clasificar_incidencia,
)


@pytest.mark.parametrize(
    ("descripcion", "esperado_servicio"),
    [
        pytest.param("X", "X", id="limite-inferior-1"),  # B1: primer válido.
        pytest.param("á" * 499, "á" * 499, id="borde-499"),  # B2: previo al máximo.
        pytest.param("ñ" * 500, "ñ" * 500, id="limite-superior-500"),  # B3.
        pytest.param("  Orquídea  ", "Orquídea", id="recorta-espacios"),  # B4.
        pytest.param(
            "Guayacán: opción 'Trasplante'",
            "Guayacán: opción 'Trasplante'",
            id="tildes-y-apostrofo",
        ),  # B5: síntesis local.
    ],
)
def test_s7_descripcion_valida_se_envia_recortada(descripcion, esperado_servicio):
    """Las descripciones entre 1 y 500 caracteres se pasan a la IA."""
    incidencia = Incidencia("INC-LIM", descripcion)
    registros = {incidencia.codigo: incidencia}
    recibidos = []

    def servicio(texto):
        recibidos.append(texto)
        return "Inventario"

    resultado = clasificar_incidencia(registros, "INC-LIM", servicio)

    assert recibidos == [esperado_servicio]
    assert resultado.categoria_sugerida == "Inventario"
    assert registros["INC-LIM"].estado == "PENDIENTE_REVISION"
    assert registros["INC-LIM"].descripcion == descripcion


@pytest.mark.parametrize(
    "descripcion",
    [
        pytest.param("", id="limite-inferior-0"),  # B6: primer inválido.
        pytest.param(" \t\n ", id="sin-contenido-tras-strip"),  # B7.
        pytest.param("ñ" * 501, id="limite-superior-501"),  # B8: primer inválido.
    ],
)
def test_s7_descripcion_invalida_lanza_value_error_sin_ia(descripcion):
    """La descripción inválida no inicia ninguna solicitud ni cambia el reporte."""
    incidencia = Incidencia("INC-ERR", descripcion)
    registros = {incidencia.codigo: incidencia}
    llamadas = []

    with pytest.raises(ValueError, match="entre 1 y 500 caracteres"):
        clasificar_incidencia(
            registros, "INC-ERR", lambda texto: llamadas.append(texto)
        )

    assert llamadas == []
    assert registros["INC-ERR"] is incidencia


def test_s7_codigo_inexistente_lanza_key_error_sin_consulta(incidencias_sinteticas):
    """Primero se comprueba la existencia de INC-404, luego se consultaría la IA."""
    llamadas = []
    with pytest.raises(KeyError, match="INC-404"):
        clasificar_incidencia(
            incidencias_sinteticas, "INC-404", lambda texto: llamadas.append(texto)
        )
    assert llamadas == []


@pytest.mark.parametrize(
    ("respuesta_ia", "categoria_esperada", "mensaje_esperado"),
    [
        pytest.param(
            "Ventas", "Ventas", "Categoría sugerida; pendiente de revisión",
            id="respuesta-permitida",
        ),  # D5: categoría válida.
        pytest.param(
            "Urgente", None, "La IA devolvió una categoría no permitida",
            id="respuesta-fuera-de-catalogo",
        ),  # D4: categoría desconocida.
        pytest.param(
            None, None, "La IA devolvió una categoría no permitida",
            id="respuesta-no-textual",
        ),  # D4: dato de tipo inesperado.
    ],
)
def test_s7_tabla_decision_respuesta(
    incidencias_sinteticas, respuesta_ia, categoria_esperada, mensaje_esperado
):
    """Con ID válido y descripción válida decide según categoría del servicio."""
    codigo = "INC-S7-02"
    original = incidencias_sinteticas[codigo]
    resultado = clasificar_incidencia(
        incidencias_sinteticas, codigo, lambda _: respuesta_ia
    )
    assert resultado.codigo == codigo
    assert resultado.categoria_sugerida == categoria_esperada
    assert resultado.mensaje == mensaje_esperado
    assert incidencias_sinteticas[codigo].estado == "PENDIENTE_REVISION"
    if categoria_esperada is None:
        assert incidencias_sinteticas[codigo] is original
    else:
        assert incidencias_sinteticas[codigo].categoria_sugerida == categoria_esperada


@pytest.mark.parametrize(
    ("error", "mensaje"),
    [
        pytest.param(
            TimeoutError("sin red"),
            "No fue posible clasificar; intente de nuevo",
            id="servicio-timeout",
        ),  # D3: OSError.
        pytest.param(ErrorProveedorIA("JSON malformado"),
                     "No fue posible clasificar; intente de nuevo",
                     id="servicio-respuesta-inutilizable"),  # D3.
    ],
)
def test_s7_tabla_decision_error_proveedor_conserva_datos(
    incidencias_sinteticas, error, mensaje
):
    """Ante un error recuperable, no elimina una categoría previa existente."""
    codigo = "INC-S7-01"
    anterior = Incidencia(
        codigo, incidencias_sinteticas[codigo].descripcion, "Interfaz"
    )
    incidencias_sinteticas[codigo] = anterior

    def servicio(_):
        raise error

    resultado = clasificar_incidencia(incidencias_sinteticas, codigo, servicio)
    assert resultado.codigo == codigo
    assert resultado.categoria_sugerida is None
    assert resultado.mensaje == mensaje
    assert incidencias_sinteticas[codigo] is anterior
    assert anterior.categoria_sugerida == "Interfaz"


def test_s7_tabla_decision_precedencia_codigo_inexistente():
    """D1: KeyError prevalece sobre descripción y errores de proveedor."""
    with pytest.raises(KeyError, match="INC-NO-EXISTE"):
        clasificar_incidencia({}, "INC-NO-EXISTE", lambda _: "Ventas")
