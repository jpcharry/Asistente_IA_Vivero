"""Persistencia SQLite y reglas de negocio del CRUD de incidencias.

Esta capa no depende del servidor web ni de OpenAI, por lo que puede
probarse sin conexión a internet y sin una API key.
"""

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from app.clasificador import CATEGORIAS_PERMITIDAS


class ValidacionIncidencia(ValueError):
    """Datos de una incidencia no cumplen el contrato del vivero."""


class IncidenciaNoEncontrada(LookupError):
    """El identificador no corresponde a una incidencia vigente."""


def validar_datos(producto: str, descripcion: str) -> tuple[str, str]:
    """Normaliza campos y valida producto (1..80) y descripción (1..500)."""
    producto = producto.strip()
    descripcion = descripcion.strip()
    if not 1 <= len(producto) <= 80:
        raise ValidacionIncidencia("El producto debe tener entre 1 y 80 caracteres")
    if not 1 <= len(descripcion) <= 500:
        raise ValidacionIncidencia(
            "La descripción debe contener entre 1 y 500 caracteres"
        )
    return producto, descripcion


def _fecha() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _como_dict(fila: sqlite3.Row | None) -> dict | None:
    if fila is None:
        return None
    resultado = dict(fila)
    resultado["codigo"] = f"INC-{resultado['id']:05d}"
    return resultado


class AlmacenIncidencias:
    """Almacén SQLite local con borrado lógico y consultas parametrizadas."""

    def __init__(self, ruta: str | Path):
        self.ruta = str(ruta)
        if self.ruta == ":memory:":
            raise ValueError("Utiliza una ruta de SQLite persistente")
        Path(self.ruta).parent.mkdir(parents=True, exist_ok=True)
        self.inicializar()

    @contextmanager
    def _conexion(self):
        conexion = sqlite3.connect(self.ruta, timeout=10)
        conexion.row_factory = sqlite3.Row
        try:
            yield conexion
            conexion.commit()
        except Exception:
            conexion.rollback()
            raise
        finally:
            conexion.close()

    def inicializar(self):
        """Crea la tabla de incidencias si no existía."""
        with self._conexion() as con:
            con.execute(
                """CREATE TABLE IF NOT EXISTS incidencias (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    producto TEXT NOT NULL,
                    descripcion TEXT NOT NULL,
                    categoria_sugerida TEXT,
                    categoria_final TEXT,
                    modelo_ia TEXT,
                    estado TEXT NOT NULL DEFAULT 'PENDIENTE_REVISION',
                    activo INTEGER NOT NULL DEFAULT 1,
                    creado_en TEXT NOT NULL,
                    actualizado_en TEXT NOT NULL
                )"""
            )
            con.execute(
                "CREATE INDEX IF NOT EXISTS idx_incidencias_activo "
                "ON incidencias(activo, id)"
            )

    def crear(self, producto: str, descripcion: str) -> dict:
        """Registra una incidencia pendiente y devuelve el registro guardado."""
        producto, descripcion = validar_datos(producto, descripcion)
        ahora = _fecha()
        with self._conexion() as con:
            cursor = con.execute(
                "INSERT INTO incidencias "
                "(producto, descripcion, creado_en, actualizado_en) "
                "VALUES (?, ?, ?, ?)",
                (producto, descripcion, ahora, ahora),
            )
            nuevo_id = cursor.lastrowid
        return self.obtener(nuevo_id)

    def obtener(self, identificador: int, incluir_archivadas: bool = False) -> dict:
        """Busca por identificador; lanza IncidenciaNoEncontrada si falta."""
        with self._conexion() as con:
            fila = con.execute(
                "SELECT * FROM incidencias WHERE id = ? "
                "AND (? = 1 OR activo = 1)",
                (identificador, int(incluir_archivadas)),
            ).fetchone()
        if fila is None:
            raise IncidenciaNoEncontrada(f"Incidencia {identificador} inexistente")
        return _como_dict(fila)

    def listar(
        self,
        *,
        buscar: str = "",
        categoria: str = "",
        estado: str = "",
        archivadas: bool = False,
    ) -> list[dict]:
        """Lista incidencias, aplicando filtros seguros por parámetros SQL."""
        texto = f"%{buscar.strip()}%"
        with self._conexion() as con:
            filas = con.execute(
                """SELECT * FROM incidencias
                   WHERE activo = ?
                     AND (? = '' OR producto LIKE ? OR descripcion LIKE ?)
                     AND (? = '' OR categoria_sugerida = ? OR categoria_final = ?)
                     AND (? = '' OR estado = ?)
                   ORDER BY id DESC""",
                (
                    0 if archivadas else 1,
                    buscar.strip(),
                    texto,
                    texto,
                    categoria,
                    categoria,
                    categoria,
                    estado,
                    estado,
                ),
            ).fetchall()
        return [_como_dict(fila) for fila in filas]

    def resumen(self) -> dict[str, int]:
        """Calcula métricas simples para el panel, sin IA."""
        with self._conexion() as con:
            datos = con.execute(
                """SELECT
                    COUNT(*) AS total,
                    SUM(CASE WHEN categoria_sugerida IS NOT NULL
                        THEN 1 ELSE 0 END) AS sugeridas,
                    SUM(CASE WHEN estado = 'PENDIENTE_REVISION'
                        THEN 1 ELSE 0 END) AS pendientes,
                    SUM(CASE WHEN estado = 'VALIDADA' THEN 1 ELSE 0 END)
                        AS validadas
                    FROM incidencias WHERE activo = 1"""
            ).fetchone()
        return {nombre: int(datos[nombre] or 0) for nombre in datos.keys()}

    def actualizar(self, identificador: int, producto: str, descripcion: str) -> dict:
        """Edita datos; invalida clasificación anterior si cambia el texto."""
        producto, descripcion = validar_datos(producto, descripcion)
        actual = self.obtener(identificador)
        cambio_texto = descripcion != actual["descripcion"]
        with self._conexion() as con:
            if cambio_texto:
                con.execute(
                    """UPDATE incidencias SET producto = ?, descripcion = ?,
                       categoria_sugerida = NULL, categoria_final = NULL,
                       modelo_ia = NULL, estado = 'PENDIENTE_REVISION',
                       actualizado_en = ? WHERE id = ? AND activo = 1""",
                    (producto, descripcion, _fecha(), identificador),
                )
            else:
                con.execute(
                    "UPDATE incidencias SET producto = ?, actualizado_en = ? "
                    "WHERE id = ? AND activo = 1",
                    (producto, _fecha(), identificador),
                )
        return self.obtener(identificador)

    def guardar_sugerencia(
        self, identificador: int, categoria: str, modelo: str
    ) -> dict:
        """Guarda una sugerencia válida; nunca cambia existencias ni estado."""
        actual = self.obtener(identificador)
        if actual["estado"] != "PENDIENTE_REVISION":
            raise ValidacionIncidencia("La incidencia ya fue validada")
        if categoria not in CATEGORIAS_PERMITIDAS.values():
            raise ValidacionIncidencia("Categoría de IA no permitida")
        with self._conexion() as con:
            con.execute(
                "UPDATE incidencias SET categoria_sugerida = ?, modelo_ia = ?, "
                "actualizado_en = ? WHERE id = ? AND activo = 1",
                (categoria, modelo, _fecha(), identificador),
            )
        return self.obtener(identificador)

    def validar_categoria(self, identificador: int, categoria: str) -> dict:
        """Permite revisión humana; solo categorías del contrato."""
        self.obtener(identificador)
        if categoria not in CATEGORIAS_PERMITIDAS.values():
            raise ValidacionIncidencia("Selecciona una categoría válida")
        with self._conexion() as con:
            con.execute(
                "UPDATE incidencias SET categoria_final = ?, estado = 'VALIDADA', "
                "actualizado_en = ? WHERE id = ? AND activo = 1",
                (categoria, _fecha(), identificador),
            )
        return self.obtener(identificador)

    def archivar(self, identificador: int) -> None:
        """Eliminación lógica: se oculta, pero queda en la base de datos."""
        self.obtener(identificador)
        with self._conexion() as con:
            con.execute(
                "UPDATE incidencias SET activo = 0, actualizado_en = ? "
                "WHERE id = ?",
                (_fecha(), identificador),
            )

    def restaurar(self, identificador: int) -> None:
        """Recupera una incidencia archivada."""
        actual = self.obtener(identificador, incluir_archivadas=True)
        if actual["activo"]:
            raise ValidacionIncidencia("La incidencia no está archivada")
        with self._conexion() as con:
            con.execute(
                "UPDATE incidencias SET activo = 1, actualizado_en = ? "
                "WHERE id = ?",
                (_fecha(), identificador),
            )
