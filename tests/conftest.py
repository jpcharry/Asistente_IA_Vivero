"""Datos ficticios de vivero usados por la suite de la semana 7."""

import pytest

from app.clasificador import Incidencia


@pytest.fixture
def incidencias_sinteticas():
    """Proporciona incidencias inventadas sin datos personales reales."""
    reportes = [
        ("INC-S7-01", "Faltan 12 orquídeas en la zona de inventario"),
        ("INC-S7-02", "La venta de cañaguate no aparece en la caja"),
        ("INC-S7-03", "La opción 'Trasplante' no abre en pantalla"),
        ("INC-S7-04", "Se registró un lote de guayacán con 0 unidades"),
    ]
    return {
        codigo: Incidencia(codigo=codigo, descripcion=descripcion)
        for codigo, descripcion in reportes
    }
