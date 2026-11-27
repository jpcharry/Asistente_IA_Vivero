"""Clasificador local de incidencias mediante aprendizaje automático sencillo.

Entrena Naive Bayes multinomial con ejemplos SINTÉTICOS del vivero.
Funciona sin API, credenciales ni conexión a Internet. No es un LLM.
"""

import math
import re
import unicodedata
from collections import Counter

# Ejemplos académicos inventados. No contienen información de clientes reales.
# Se pueden ampliar después de evaluar el comportamiento con casos reales.
EJEMPLOS_ENTRENAMIENTO: dict[str, tuple[str, ...]] = {
    "Inventario": (
        "El conteo físico de plantas no coincide con el inventario registrado",
        "El sistema registra 60 plantas pero físicamente solamente hay 48",
        "El sistema indica 60 plantas disponibles y físicamente encuentro 48",
        "El sistema indica 48 unidades pero físicamente contamos 45",
        "Las plantas físicas no son las mismas que aparecen en el sistema",
        "Tenemos 48 rosas en bodega pero aparecen 60 unidades disponibles",
        "Faltan tres materas en las existencias de la zona de cultivo",
        "El stock de fertilizante figura duplicado en el almacén",
        "La cantidad del producto registrada es distinta del conteo real",
        "No se descontaron las unidades después de un traslado de plantas",
        "El lote de cactus tiene existencias negativas en el inventario",
        "El sistema muestra más unidades de abono que las que quedan",
        "Hay una diferencia de inventario entre el vivero y la bodega",
        "No aparece el movimiento de entrada del lote de orquídeas",
        "El producto fue trasladado de zona pero no se actualizó el stock",
        "El conteo de semillas es menor a las existencias del sistema",
        "El kardex refleja cantidades que no corresponden al conteo físico",
        "El lote de plantas tiene un saldo de unidades equivocado",
    ),
    "Ventas": (
        "Al registrar la venta de cinco bultos de abono aparece un error",
        "El sistema no permite finalizar la venta de fertilizantes",
        "No se generó el recibo después de cobrar la compra",
        "El pago de la compra quedó pendiente y no aparece confirmado",
        "La caja no permite facturar las rosas al cliente",
        "Al cobrar la transacción se duplicó la factura de venta",
        "El total de la venta no aplica el descuento al cliente",
        "El punto de venta no registra el pago con tarjeta",
        "La venta de sustrato fue rechazada al terminar la operación",
        "No puedo cerrar una venta porque sale un error de pago",
        "El comprobante de la transacción de compra tiene un valor incorrecto",
        "La factura no se genera cuando el cajero confirma el cobro",
        "La caja marca fallido el pago de una compra de plantas",
        "Al finalizar la compra no se crea la venta en el historial",
    ),
    "Interfaz": (
        "La pantalla de registrar productos se queda en blanco",
        "El botón de guardar no responde al hacer clic",
        "El menú de inventario no aparece en el navegador",
        "El formulario se sale de la pantalla en el celular",
        "No carga la página de inicio del sistema",
        "Las letras del panel se superponen con los botones",
        "El diseño de la tabla se desordena cuando abro el reporte",
        "La interfaz muestra el botón de editar fuera de lugar",
        "La ventana se congela al abrir la sección de usuarios",
        "El icono de búsqueda desapareció de la pantalla",
        "Los colores y campos del formulario no se ven correctamente",
        "El enlace del menú me lleva a una página en blanco",
        "La vista web no se adapta al ancho de mi teléfono",
        "Al navegar al módulo de reportes no aparece la tabla",
    ),
    "Otro": (
        "El teléfono del vivero dejó de sonar por la mañana",
        "Necesitamos organizar el horario del personal para el sábado",
        "La puerta del invernadero necesita mantenimiento",
        "La manguera de riego tiene una fuga de agua",
        "Quiero preguntar por el horario de apertura del local",
        "El ventilador del invernadero hace demasiado ruido",
        "La luz de la oficina se apagó y hay que cambiarla",
        "El proveedor no ha entregado los uniformes del personal",
        "El camino de entrada al vivero necesita limpieza",
        "La llave del depósito de herramientas se perdió",
        "Hay una gotera en el techo del área de atención",
        "El encargado solicita más sillas para la sala de espera",
        "El transporte de tierra llegó tarde por el tráfico",
        "La reunión del equipo debe cambiar de horario",
    ),
}

# Quitar conectores frecuentes evita que dominen las palabras informativas.
_PALABRAS_COMUNES = frozenset(
    "el la los las un una unos unas de del al en con por para que se y o "
    "su sus es son esta esto este hay tiene tener como cuando desde "
    "pero sin sobre no me mi lo le mas muy fue esta ese esa "
    "sistema problema error puedo puede aparece registrar registrado "
    "registro realizar reporte operacion".split()
)


def _palabras(texto: str) -> list[str]:
    """Normaliza tildes, puntuación y mayúsculas sin leer datos externos."""
    sin_tildes = unicodedata.normalize("NFKD", texto.casefold())
    limpio = "".join(c for c in sin_tildes if not unicodedata.combining(c))
    return [
        palabra
        for palabra in re.findall(r"[a-z]+", limpio)
        if len(palabra) > 2 and palabra not in _PALABRAS_COMUNES
    ]


class ClasificadorLocal:
    """Modelo Naive Bayes multinomial entrenado con ejemplos sintéticos.

    Devuelve una de las cuatro categorías definidas en el proyecto.
    Ante un texto sin vocabulario reconocible, utiliza «Otro».
    """

    def __init__(self) -> None:
        self.conteos: dict[str, Counter[str]] = {}
        self.totales: dict[str, int] = {}
        vocabulario: set[str] = set()
        for categoria, ejemplos in EJEMPLOS_ENTRENAMIENTO.items():
            tokens = Counter(
                palabra for ejemplo in ejemplos for palabra in _palabras(ejemplo)
            )
            self.conteos[categoria] = tokens
            self.totales[categoria] = sum(tokens.values())
            vocabulario.update(tokens)
        self.vocabulario = frozenset(vocabulario)

    def __call__(self, descripcion: str) -> str:
        """Clasifica texto con probabilidades de palabras y suavizado de Laplace.

        Lanza ValueError si el texto está vacío o excede 500 caracteres.
        Esta comprobación coincide con el contrato de las incidencias.
        """
        if not isinstance(descripcion, str) or not 1 <= len(descripcion.strip()) <= 500:
            raise ValueError("La descripción debe contener entre 1 y 500 caracteres")

        palabras = [
            palabra for palabra in _palabras(descripcion)
            if palabra in self.vocabulario
        ]
        if not palabras:
            return "Otro"

        tam_vocabulario = len(self.vocabulario)
        puntuaciones: dict[str, float] = {}
        for categoria, conteos in self.conteos.items():
            denominador = self.totales[categoria] + tam_vocabulario
            puntuaciones[categoria] = sum(
                math.log((conteos[palabra] + 1) / denominador)
                for palabra in palabras
            )
        return max(puntuaciones, key=puntuaciones.get)


# Se entrena una vez; no se hacen descargas ni solicitudes HTTP.
_MODELO_LOCAL = ClasificadorLocal()


def clasificar_local(descripcion: str) -> str:
    """Punto de entrada para la web y para pruebas unitarias sin Internet."""
    return _MODELO_LOCAL(descripcion)
