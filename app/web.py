"""Interfaz web académica del vivero, con clasificación local u OpenAI.

La modalidad local funciona sin API Key, Internet o gasto.
La modalidad OpenAI es opcional y puede consumir créditos.
"""

import os
import secrets
from collections.abc import Callable
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

from app.almacen_sqlite import (
    AlmacenIncidencias,
    IncidenciaNoEncontrada,
    ValidacionIncidencia,
)
from app.clasificador import Incidencia, clasificar_incidencia
from app.clasificador_local import clasificar_local
from app.proveedor_openai import ProveedorOpenAI

BASE = Path(__file__).resolve().parent.parent
TEMPLATES = Jinja2Templates(directory=str(BASE / "templates"))


def _categoria_opciones() -> list[str]:
    return ["Inventario", "Ventas", "Interfaz", "Otro"]


def _mensaje(request: Request, texto: str, nivel: str = "success") -> None:
    """Guarda un mensaje breve en la sesión firmada para el siguiente GET."""
    request.session["mensaje"] = {"texto": texto, "nivel": nivel}


def _token(request: Request) -> str:
    token = request.session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        request.session["csrf_token"] = token
    return token


def _proteger(request: Request, csrf_token: str) -> None:
    """Evita envíos cruzados accidentales con un token de formulario."""
    almacenado = request.session.get("csrf_token", "")
    if not almacenado or not secrets.compare_digest(almacenado, csrf_token):
        raise HTTPException(status_code=403, detail="Formulario no autorizado")


def _render(request: Request, plantilla: str, **contexto):
    mensaje = request.session.pop("mensaje", None)
    return TEMPLATES.TemplateResponse(
        request=request,
        name=plantilla,
        context={
            "csrf_token": _token(request),
            "mensaje": mensaje,
            "categorias": _categoria_opciones(),
            "openai_habilitado": bool(os.getenv("OPENAI_API_KEY", "").strip()),
            "modelo": os.getenv("OPENAI_MODEL", "gpt-6-luna"),
            **contexto,
        },
    )


def crear_app(
    ruta_bd: str | Path | None = None,
    crear_proveedor: Callable[[], Callable[[str], str]] | None = None,
) -> FastAPI:
    """Construye la web; permite sustituir OpenAI por un doble en pruebas."""
    app = FastAPI(
        title="Vivero IA | Incidencias",
        description="CRUD académico local de incidencias del vivero",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.add_middleware(
        SessionMiddleware,
        secret_key=os.getenv("WEB_SECRET_KEY") or secrets.token_hex(32),
        same_site="lax",
        https_only=False,  # HTTP local. Para publicar, exigir HTTPS.
    )
    app.mount("/static", StaticFiles(directory=str(BASE / "static")), name="static")
    ubicacion = (
        ruta_bd or os.getenv("VIVERO_DB_PATH") or BASE / "var" / "vivero.sqlite3"
    )
    app.state.almacen = AlmacenIncidencias(ubicacion)

    if crear_proveedor is None:
        def proveedor_por_defecto() -> Callable[[str], str]:
            clave = os.getenv("OPENAI_API_KEY", "").strip()
            if not clave:
                raise ValidacionIncidencia(
                    "Configura OPENAI_API_KEY antes de clasificar con OpenAI"
                )
            return ProveedorOpenAI(
                clave,
                model=os.getenv("OPENAI_MODEL", "gpt-6-luna"),
            )

        crear_proveedor = proveedor_por_defecto
    app.state.crear_proveedor = crear_proveedor

    def obtener_o_404(identificador: int, archivadas: bool = False) -> dict:
        try:
            return app.state.almacen.obtener(
                identificador,
                incluir_archivadas=archivadas,
            )
        except IncidenciaNoEncontrada as exc:
            raise HTTPException(
                status_code=404, detail="Incidencia no encontrada"
            ) from exc

    @app.get("/", name="inicio")
    def inicio(
        request: Request, buscar: str = "", categoria: str = "", estado: str = ""
    ):
        """Pantalla principal con filtros, indicadores y tabla de incidencias."""
        registros = app.state.almacen.listar(
            buscar=buscar,
            categoria=categoria,
            estado=estado,
        )
        return _render(
            request,
            "inicio.html",
            incidencias=registros,
            resumen=app.state.almacen.resumen(),
            filtros={"buscar": buscar, "categoria": categoria, "estado": estado},
        )

    @app.get("/incidencias/nueva", name="nueva")
    def nueva(request: Request):
        """Muestra el formulario para registrar la incidencia."""
        return _render(request, "formulario.html", incidencia=None, error=None)

    @app.post("/incidencias", name="crear")
    def crear(
        request: Request,
        csrf_token: Annotated[str, Form()],
        producto: Annotated[str, Form()],
        descripcion: Annotated[str, Form()],
    ):
        """Registra una incidencia después de validar el formulario."""
        _proteger(request, csrf_token)
        try:
            guardada = app.state.almacen.crear(producto, descripcion)
        except ValidacionIncidencia as exc:
            return _render(
                request,
                "formulario.html",
                incidencia={"producto": producto, "descripcion": descripcion},
                error=str(exc),
            )
        _mensaje(request, f"{guardada['codigo']} registrada correctamente")
        return RedirectResponse(url=f"/incidencias/{guardada['id']}", status_code=303)

    @app.get("/incidencias/{identificador}", name="detalle")
    def detalle(request: Request, identificador: int):
        """Muestra descripción, categoría sugerida y validación humana."""
        incidencia = obtener_o_404(identificador)
        return _render(request, "detalle.html", incidencia=incidencia)

    @app.get("/incidencias/{identificador}/editar", name="editar")
    def editar(request: Request, identificador: int):
        """Muestra los datos de una incidencia existente para actualizarlos."""
        incidencia = obtener_o_404(identificador)
        return _render(request, "formulario.html", incidencia=incidencia, error=None)

    @app.post("/incidencias/{identificador}/editar", name="actualizar")
    def actualizar(
        request: Request,
        identificador: int,
        csrf_token: Annotated[str, Form()],
        producto: Annotated[str, Form()],
        descripcion: Annotated[str, Form()],
    ):
        """Edita una incidencia; cambiar el texto invalida la sugerencia previa."""
        _proteger(request, csrf_token)
        actual = obtener_o_404(identificador)
        try:
            app.state.almacen.actualizar(identificador, producto, descripcion)
        except ValidacionIncidencia as exc:
            return _render(
                request,
                "formulario.html",
                incidencia={
                    **actual,
                    "producto": producto,
                    "descripcion": descripcion,
                },
                error=str(exc),
            )
        _mensaje(request, "Incidencia actualizada correctamente")
        return RedirectResponse(url=f"/incidencias/{identificador}", status_code=303)

    @app.post(
        "/incidencias/{identificador}/clasificar-local", name="clasificar_local"
    )
    def clasificar_sin_internet(
        request: Request,
        identificador: int,
        csrf_token: Annotated[str, Form()],
    ):
        """Clasifica con Naive Bayes local, sin API Key ni conexión de red."""
        _proteger(request, csrf_token)
        actual = obtener_o_404(identificador)
        if actual["estado"] != "PENDIENTE_REVISION":
            _mensaje(
                request, "Ya está validada; edita el texto para reclasificar", "error"
            )
            return RedirectResponse(
                url=f"/incidencias/{identificador}", status_code=303
            )

        codigo = actual["codigo"]
        temporal = {
            codigo: Incidencia(
                codigo=codigo,
                descripcion=actual["descripcion"],
                categoria_sugerida=actual["categoria_sugerida"],
            )
        }
        resultado = clasificar_incidencia(temporal, codigo, clasificar_local)
        if resultado.categoria_sugerida:
            app.state.almacen.guardar_sugerencia(
                identificador,
                resultado.categoria_sugerida,
                "Naive Bayes local (datos sintéticos)",
            )
            _mensaje(
                request,
                "Modelo local sugirió: "
                f"{resultado.categoria_sugerida}. Revisa el resultado.",
            )
        else:
            _mensaje(request, resultado.mensaje, "error")
        return RedirectResponse(url=f"/incidencias/{identificador}", status_code=303)

    @app.post("/incidencias/{identificador}/clasificar", name="clasificar")
    def clasificar(
        request: Request,
        identificador: int,
        csrf_token: Annotated[str, Form()],
    ):
        """Consulta OpenAI y guarda solo la sugerencia de categoría válida."""
        _proteger(request, csrf_token)
        actual = obtener_o_404(identificador)
        if actual["estado"] != "PENDIENTE_REVISION":
            _mensaje(
                request, "Ya está validada; edita el texto para reclasificar", "error"
            )
            return RedirectResponse(
                url=f"/incidencias/{identificador}", status_code=303
            )
        try:
            proveedor = app.state.crear_proveedor()
        except ValidacionIncidencia as exc:
            _mensaje(request, str(exc), "error")
            return RedirectResponse(
                url=f"/incidencias/{identificador}", status_code=303
            )
        codigo = actual["codigo"]
        temporal = {
            codigo: Incidencia(
                codigo=codigo,
                descripcion=actual["descripcion"],
                categoria_sugerida=actual["categoria_sugerida"],
            )
        }
        resultado = clasificar_incidencia(temporal, codigo, proveedor)
        if resultado.categoria_sugerida:
            app.state.almacen.guardar_sugerencia(
                identificador,
                resultado.categoria_sugerida,
                os.getenv("OPENAI_MODEL", "gpt-6-luna"),
            )
            _mensaje(
                request,
                f"OpenAI sugirió: {resultado.categoria_sugerida}. Revisa el resultado.",
            )
        else:
            _mensaje(request, resultado.mensaje, "error")
        return RedirectResponse(url=f"/incidencias/{identificador}", status_code=303)

    @app.post("/incidencias/{identificador}/validar", name="validar")
    def validar(
        request: Request,
        identificador: int,
        csrf_token: Annotated[str, Form()],
        categoria: Annotated[str, Form()],
    ):
        """Registra aprobación/corrección humana, sin modificar inventario."""
        _proteger(request, csrf_token)
        obtener_o_404(identificador)
        try:
            app.state.almacen.validar_categoria(identificador, categoria)
        except ValidacionIncidencia as exc:
            _mensaje(request, str(exc), "error")
        else:
            _mensaje(request, "Clasificación validada por un usuario")
        return RedirectResponse(url=f"/incidencias/{identificador}", status_code=303)

    @app.post("/incidencias/{identificador}/archivar", name="archivar")
    def archivar(
        request: Request,
        identificador: int,
        csrf_token: Annotated[str, Form()],
    ):
        """Archiva (borrado lógico) una incidencia con confirmación en interfaz."""
        _proteger(request, csrf_token)
        obtener_o_404(identificador)
        app.state.almacen.archivar(identificador)
        _mensaje(request, "Incidencia archivada; puede restaurarse después")
        return RedirectResponse(url="/", status_code=303)

    @app.get("/archivadas", name="archivadas")
    def archivadas(request: Request):
        """Lista registros archivados para recuperarlos, si hace falta."""
        return _render(
            request,
            "archivadas.html",
            incidencias=app.state.almacen.listar(archivadas=True),
        )

    @app.post("/incidencias/{identificador}/restaurar", name="restaurar")
    def restaurar(
        request: Request,
        identificador: int,
        csrf_token: Annotated[str, Form()],
    ):
        """Restaura un registro previamente archivado."""
        _proteger(request, csrf_token)
        obtener_o_404(identificador, archivadas=True)
        try:
            app.state.almacen.restaurar(identificador)
        except ValidacionIncidencia as exc:
            _mensaje(request, str(exc), "error")
        else:
            _mensaje(request, "Incidencia restaurada")
        return RedirectResponse(url="/archivadas", status_code=303)

    return app


app = crear_app()
