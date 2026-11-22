"""Semana 7: prueba tres mutaciones, de una en una, y las deshace con git restore.

Seguridad: aborta si el repositorio tiene cambios sin guardar. Ejecuta las
mutaciones en el repositorio local sin hacer commits y restaura cada archivo.
No altera los tests ni requiere API keys. Produce evidencias/semana7_mutaciones.txt.
"""

from __future__ import annotations

import subprocess
import sys
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

# (identificador, archivo, texto original, cambio erróneo, pruebas objetivo)
MUTACIONES = [
    (
        "M1-categoria-sin-casefold",
        "app/clasificador.py",
        "CATEGORIAS_PERMITIDAS.get(respuesta.strip().casefold())",
        "CATEGORIAS_PERMITIDAS.get(respuesta.strip())",
        "tests/test_s7_categorias.py",
    ),
    (
        "M2-rechazar-descripcion-500",
        "app/clasificador.py",
        "if not 1 <= len(descripcion) <= 500:",
        "if not 1 <= len(descripcion) < 500:",
        "tests/test_s7_clasificacion.py",
    ),
    (
        "M3-aceptar-65537-bytes",
        "app/proveedor_openai.py",
        "if len(cuerpo) > MAX_BYTES_RESPUESTA:",
        "if len(cuerpo) > MAX_BYTES_RESPUESTA + 1:",
        "tests/test_s7_proveedor.py",
    ),
]


def ejecutar(*args: str) -> subprocess.CompletedProcess[str]:
    """Ejecuta un comando dentro del repositorio y captura salida y estado."""
    # Comandos definidos en MUTACIONES, sin shell ni entradas del usuario.
    return subprocess.run(  # noqa: S603
        list(args), cwd=RAIZ, capture_output=True, text=True, check=False
    )


def git_restaurar(ruta: str) -> None:
    """Restaura el archivo temporalmente modificado desde el último commit."""
    resultado = ejecutar("git", "restore", "--", ruta)
    if resultado.returncode:
        raise RuntimeError(f"No se pudo restaurar {ruta}: {resultado.stderr}")


def main() -> int:
    """Comprueba línea base, introduce mutantes y registra su detección."""
    estado = ejecutar("git", "status", "--porcelain")
    if estado.returncode:
        print("ERROR: ejecuta el script desde un repositorio Git válido.")
        return 2
    if estado.stdout.strip():
        print("ERROR: hay archivos modificados/sin seguimiento.")
        print("Registra tus cambios con git add y git commit antes de continuar.")
        return 2

    base = ejecutar(sys.executable, "-m", "pytest", "-q")
    if base.returncode:
        print("ERROR: la suite original no está en verde; no se aplican mutaciones.")
        print(base.stdout[-2000:])
        return 2

    marca = datetime.now().astimezone().isoformat(timespec="seconds")
    informe = [
        "Semana 7 — Evidencia reproducible de pruebas de mutación",
        f"Fecha del entorno de prueba: {marca}",
        "Entorno: repositorio local; sin acceso a servicios externos.",
        f"Suite base: {base.stdout.strip()}",
        "",
    ]
    detectados = 0
    for nombre, archivo, original, mutado, prueba in MUTACIONES:
        ruta = RAIZ / archivo
        texto = ruta.read_text(encoding="utf-8")
        if texto.count(original) != 1:
            print(f"ERROR: no se encontró una única coincidencia para {nombre}.")
            informe.append(f"{nombre}: OMITIDO (código distinto del esperado).")
            continue
        print(f"Introduciendo {nombre} y ejecutando {prueba}...")
        ruta.write_text(texto.replace(original, mutado, 1), encoding="utf-8")
        try:
            resultado = ejecutar(sys.executable, "-m", "pytest", "-q", prueba)
        finally:
            git_restaurar(archivo)

        fallo_prueba = resultado.returncode != 0 and "FAILED" in resultado.stdout
        detectados += int(fallo_prueba)
        informe.extend(
            [
                f"Mutación: {nombre}",
                f"Archivo: {archivo}",
                f"Modificación: {original}  ==>  {mutado}",
                f"Pruebas: {prueba}",
                f"Salida esperada: al menos un FAILED; observado: "
                f"{'DETECTADA' if fallo_prueba else 'NO DETECTADA'}",
                f"Código de salida: {resultado.returncode}",
                resultado.stdout[-4000:].strip(),
                "Restauración: git restore -- " + archivo,
                "",
            ]
        )

    verificacion_final = ejecutar(sys.executable, "-m", "pytest", "-q")
    informe.extend(
        [
            f"Mutaciones detectadas: {detectados}/{len(MUTACIONES)}",
            "Suite tras git restore:",
            verificacion_final.stdout.strip(),
        ]
    )
    archivo_evidencia = RAIZ / "evidencias" / "semana7_mutaciones.txt"
    archivo_evidencia.parent.mkdir(exist_ok=True)
    archivo_evidencia.write_text("\n".join(informe) + "\n", encoding="utf-8")
    print(f"Mutaciones detectadas: {detectados}/{len(MUTACIONES)}")
    print("Evidencia: evidencias/semana7_mutaciones.txt")
    if verificacion_final.returncode:
        print("ERROR: la suite final no pasó después de las restauraciones.")
        return 1
    return 0 if detectados == len(MUTACIONES) else 1


if __name__ == "__main__":
    raise SystemExit(main())
