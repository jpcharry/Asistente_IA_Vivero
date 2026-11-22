# Guía práctica para entregar la Semana 7 — Asistente de IA del vivero

**Estudiante:** Juan Pablo Charry Herrera  
**Asignatura:** Seminario Inteligencia Artificial Aplicada al Ciclo de Vida del Software  
**Fecha límite de la guía:** domingo **22 de noviembre de 2026, 7:00 p. m.** (verifica que la actividad siga abierta en Moodle).

## Antes de comenzar

Esta actividad continúa tu **repositorio de la Semana 6**. No crees otro proyecto ni sustituyas su historial Git. La guía solicita diseñar y probar **tres funciones de reglas**, una con varias condiciones, hacer tablas por equivalencias y fronteras, generar y revisar tests con IA, detectar **tres mutaciones**, usar datos sintéticos y actualizar la bitácora. **La entrega es el enlace del repositorio actualizado**.

El ZIP de archivos de Semana 7 trae:

- `tests/conftest.py`: fixture de cuatro incidencias ficticias del vivero.
- `tests/test_s7_categorias.py`: 11 casos parametrizados para categorías.
- `tests/test_s7_clasificacion.py`: 15 casos para validación y tabla de decisión.
- `tests/test_s7_proveedor.py`: 13 casos para JSON, errores y límites de bytes.
- `registro_pruebas.md`: tablas de casos, reglas, ambigüedades, pruebas descartadas/corregidas, mutaciones y datos.
- `bitacora_ia.md`: conserva entradas de Semanas 5 y 6, y agrega tres de Semana 7.
- `README.md`: descripción y comandos añadidos para Semana 7.
- `herramientas/probar_mutaciones_semana7.py`: comprueba 3 errores temporales y los revierte con Git.
- `evidencias/semana7_mutaciones_ejemplo.txt`: resultados **de una copia aislada**; no sustituye la evidencia de tu equipo.
- `evidencias/semana7_suite_referencia.txt`: 57 pruebas aprobadas en la copia de validación.

## Paso 1. Conserva tu repositorio y copia los archivos

1. Abre **VS Code** en la carpeta que ya tienes publicada en GitHub: `Charry_JuanPablo_S5_AsistenteIA_Vivero`.
2. En la terminal PowerShell, confirma que estás en el repositorio:

   ```powershell
   git status
   git branch --show-current
   git remote -v
   ```

3. **Si tienes cambios pendientes**, no los borres; haz una copia de respaldo y revísalos antes de mezclar archivos.
4. Descomprime `Semana7_Archivos_para_agregar.zip` en una carpeta temporal. **Copia su contenido** a la **raíz** del repositorio (la carpeta donde está `README.md`): combina `tests/`, `evidencias/` y `herramientas/`. **Reemplaza `README.md` y `bitacora_ia.md` solo después de comprobar** que no escribiste cambios propios en ellos desde la copia de Semana 6. Si los modificaste, incorpora únicamente la sección 9 del README y la sección Semana 7 de la bitácora.
5. **Nunca sustituyas ni elimines `.git/`**. El paquete incremental no contiene esa carpeta.

> ⚠️ La versión utilizada para crear estos archivos procede del ZIP de Semana 6 compartido en la conversación. Si tu GitHub contiene cambios posteriores, la suite puede requerir ajustes justificados al contrato actual; no cambies esperados a ciegas.

## Paso 2. Comprueba la suite completa

En VS Code con `(.venv)` activo:

```powershell
python -m pip install -r requirements.txt
python -m pytest -v
```

**Resultado de referencia:** `57 passed` (18 previas + 39 nuevas). Puede cambiar si añadiste otras pruebas a tu repositorio, pero **todas deben aprobar**. El adaptador OpenAI está simulado; no necesitas API key ni conexión de red.

Ejecuta también:

```powershell
python -m ruff check .
```

**Resultado buscado:** `All checks passed!`. El entorno donde se preparó el paquete no tenía Ruff instalado y no fue posible descargarlo; por eso **debes verificar este punto en tu equipo o GitHub Actions**, sin afirmar que ya pasó aquí.

## Paso 3. Revisa el diseño: no entregues pruebas que no comprendes

Abre `registro_pruebas.md` y comprueba cada regla contra el README original de la Semana 6:

1. **Categoría:** cuatro etiquetas; `Urgente` es inválida, no se transforma en `Otro`.
2. **Descripción:** después de `strip()`, mínimo 1 y máximo 500 caracteres. Por eso se prueban **0, 1, 499, 500 y 501**.
3. **Proveedor:** a **65.536 bytes** se permite una respuesta JSON válida; a **65.537 bytes** debe rechazarse.
4. **Condiciones combinadas:** si el código no existe, no se consulta la IA; si la descripción falla, tampoco; si falla el proveedor, no se altera una sugerencia previa.
5. **Esperados:** deben salir de esas reglas documentadas, no de copiar el resultado del programa. Algunas reglas técnicas de seguridad no vienen del cliente; así se declara en el registro.

Comprueba que cada fila esté cubierta por un `pytest.param` identificado. Si el profesor pregunta, explica **por qué** una entrada es válida o inválida y qué observa el `assert`.

## Paso 4. Haz el commit de las pruebas ANTES de los mutantes

Una vez verificado el contenido:

```powershell
git add tests/ registro_pruebas.md bitacora_ia.md README.md herramientas/ evidencias/semana7_mutaciones_ejemplo.txt evidencias/semana7_suite_referencia.txt GUIA_SEMANA7.md
git commit -m "test: agregar suite formal y registro semana 7"
git status
```

Asegúrate de que aparezca `nothing to commit, working tree clean`. Si no estás seguro de un archivo, usa `git diff --cached` antes del commit. **No incluyas `.venv`, `.env` ni claves de API**.

## Paso 5. Comprueba tres errores intencionales (mutación)

El profesor exige introducir tres defectos **uno a la vez**, ejecutar los tests y revertir con `git restore`. Ya viene un script para que no tengas que dejar errores en tus archivos manualmente:

```powershell
python herramientas/probar_mutaciones_semana7.py
```

El script aborta si ve modificaciones sin registrar, y para cada mutación hace lo siguiente:

- **M1.** Quita `.casefold()` de `app/clasificador.py`: las categorías de distinta capitalización deben fallar.
- **M2.** Cambia `<= 500` por `< 500` en la validación: el caso de exactamente 500 caracteres debe fallar.
- **M3.** Cambia el límite de bytes para permitir 65.537: debe fallar la prueba de respuesta excesiva.

Después de cada prueba roja, el script ejecuta `git restore -- <archivo>` sobre **el archivo modificado por ese mutante**. Al final ejecuta toda la suite otra vez, y debe mostrar:

```text
Mutaciones detectadas: 3/3
Evidencia: evidencias/semana7_mutaciones.txt
```

⚠️ **No ejecutes el script mientras tengas trabajo sin guardar:** `git restore` perdería los cambios de los archivos intervenidos; por seguridad, el script se niega a ejecutarse si `git status` no está limpio.

Comprueba que la implementación quedó intacta:

```powershell
python -m pytest -v
git status
```

En el registro, sección 3, completa o ajusta las observaciones de tu ejecución. Abre `evidencias/semana7_mutaciones.txt` y comprueba la salida real (fallos de cada mutante y suite final verde). Este archivo **sí será evidencia de tu propia ejecución**.

Si quieres hacer las mutaciones manualmente, usa los tres cambios indicados, uno a la vez, ejecutando el archivo `tests/test_s7_*.py` correspondiente y `git restore -- app/clasificador.py` o `git restore -- app/proveedor_openai.py` al terminar cada intento. **No hagas commits de código defectuoso**.

## Paso 6. Completa la bitácora de IA y anota los resultados propios

Revisa las entradas `S7-01`, `S7-02` y `S7-03` en `bitacora_ia.md`, que documentan: (1) diseño de casos, (2) código de pytest, (3) datos sintéticos. Describe **tus propias comprobaciones**, los ajustes que realizaste y el resultado de GitHub Actions. No atribuyas al cliente decisiones técnicas que no aprobó ni afirmes que utilizaste una API real.

Guarda y registra la evidencia final:

```powershell
git add registro_pruebas.md bitacora_ia.md evidencias/semana7_mutaciones.txt
git commit -m "test: registrar tres mutaciones detectadas semana 7"
```

Si no cambiaste el registro o la bitácora, igualmente agrega el log y haz el commit de evidencia. Puedes agregar una captura del terminal si el docente la solicita; **la guía no exige capturas**.

## Paso 7. Publica en el mismo GitHub de siempre

```powershell
git status
git push origin main
```

Si tu rama no es `main`, sustituye el nombre por el resultado de `git branch --show-current` (no hagas un push a una rama diferente por accidente).

En GitHub verifica:

- `tests/` incluye los tres `test_s7_*.py` y el `conftest.py`.
- `registro_pruebas.md` aparece en la raíz.
- `bitacora_ia.md` tiene tres entradas de Semana 7.
- `evidencias/semana7_mutaciones.txt` muestra **tres errores detectados y restaurados**.
- La ejecución más reciente de **Actions** está verde y, si el flujo lo incluye, ejecutó Ruff, pytest y pip-audit para el commit nuevo.

## Paso 8. Entrega en Moodle

Pega **el enlace al mismo repositorio GitHub actualizado**. Si es privado, da acceso de lectura al profesor. Solo si no usas repositorio en línea, la guía permite un ZIP con `.git/` para demostrar historial.

Texto breve que puedes adaptar para Moodle:

> Entrega Semana 7 — Asistente de IA para clasificar incidencias del vivero. Actualicé el repositorio con pruebas parametrizadas para tres reglas de negocio, tablas de equivalencia y límites, tabla de decisión, datos sintéticos y registro de pruebas. También anexé la revisión de pruebas propuestas por IA y la evidencia de tres mutaciones detectadas y revertidas. La bitácora contiene las entradas de la Semana 7. Repositorio: [ENLACE].

**No entregues afirmaciones que no hayas comprobado:** el trabajo hecho en la copia de validación es una base verificable, pero debes ejecutar el proyecto en tu VS Code, revisar cada regla y registrar tus resultados.

## Preguntas que podría hacerte el profesor

**¿Qué es una partición de equivalencia?** Un conjunto de entradas que deberían producir el mismo comportamiento por una misma regla; por ejemplo, un texto de 501 caracteres y uno de 600 se rechazan por superar el máximo.

**¿Qué es un valor límite?** El punto de transición entre dos particiones: 500 caracteres se acepta y 501 se rechaza, conforme a la regla.

**¿Para qué sirve la tabla de decisión?** Para cubrir combinaciones de ID existente, descripción válida, disponibilidad del proveedor y respuesta reconocida, sin omitir precedencias.

**¿Por qué el esperado no viene del código?** Porque si el código está equivocado, copiar su resultado convertiría el defecto en una supuesta prueba correcta. El esperado se define primero con el contrato.

**¿Qué demuestra una mutación?** Que un error introducido a propósito hace fallar al menos una prueba; verde sin mutaciones no demuestra por sí solo que la prueba detecte errores.

**¿Se probó una IA real?** No. El ejercicio es una suite de pruebas unitarias del contrato, por eso se usan dobles de prueba, no peticiones externas.
