# Registro de pruebas — Semana 7

**Proyecto:** Asistente de IA para clasificar incidencias en un sistema de inventario de vivero  
**Estudiante:** Juan Pablo Charry Herrera  
**Fecha de preparación:** 2026-11-22  
**Base:** módulo de la Semana 6 (18 pruebas previas). Las pruebas agregadas se ejecutan sin claves y sin Internet.

> **Alcance de la evidencia:** los resultados indicados se obtuvieron en una **copia de trabajo aislada** a partir del ZIP de la Semana 6. Antes de entregar, ejecuta la suite y las mutaciones en **tu propio repositorio** para obtener tu evidencia, revisa las decisiones y registra los commits reales. No se afirma que el cliente haya ratificado nuevas reglas en esta semana.

## 1. Tabla de casos

### Regla A — `_categoria_valida(respuesta)`

**Regla completa (oráculo):** el catálogo de la HU-03 contiene únicamente **Inventario, Ventas, Interfaz y Otro**. Una cadena equivalente a una de estas etiquetas, después de quitar espacios periféricos y normalizar mayúsculas/minúsculas, devuelve la etiqueta canónica. Un valor fuera del catálogo, vacío o de tipo distinto de `str` devuelve `None`; **nunca** transforma una etiqueta desconocida en `Otro`.

**Origen del esperado:** catálogo y contrato del `README.md` de la Semana 6 y HU-03. La normalización de espacios y capitalización es parte del contrato documentado, no una suposición extraída de la ejecución.

| Técnica | Partición o límite | Entrada | Esperado | Prueba que lo cubre |
|---|---|---|---|---|
| Partición válida | Inventario canónico | `"Inventario"` | `"Inventario"` | `test_s7_categoria_segun_catalogo[catalogo-inventario]` |
| Partición válida | Ventas con espacios y caja mixta | `"  vEnTaS  "` | `"Ventas"` | `[normaliza-espacios]` |
| Partición válida | Interfaz con tabulador/salto de línea | `"\tINTERFAZ\n"` | `"Interfaz"` | `[normaliza-mayusculas]` |
| Partición válida y borde categórico | Etiqueta corta completa | `"Otro"` | `"Otro"` | `[catalogo-otro]` |
| Límite categórico inválido | Nombre incompleto, falta un carácter | `"Otr"` | `None` | `[texto-un-caracter-menos]` |
| Partición inválida | Etiqueta desconocida | `"Urgente"` | `None` | `[etiqueta-no-permitida]` |
| Límite 0 | Cadena vacía | `""` | `None` | `[texto-vacio]` |
| Partición inválida | Solo espacios | `"  "` | `None` | `[solo-espacios]` |
| Partición inválida | Nulo | `None` | `None` | `[valor-nulo]` |
| Partición inválida | Número 0, tipo incorrecto | `0` | `None` | `[numero-cero]` |
| Partición inválida | Lista en lugar de cadena | `["Inventario"]` | `None` | `[lista-no-admitida]` |

**Ambigüedades:** el contrato no define sinónimos (`"Existencias"`, `"stock"`), traducciones ni equivalencias con acentos. Se rechazan sin reinterpretarlos. Esos nuevos mapeos necesitarían validación con el cliente/docente antes de convertirse en requisitos.

### Regla B — `clasificar_incidencia(incidencias, codigo, servicio_ia)`

**Regla completa (oráculo):** el código debe existir (`KeyError` si no). La descripción, tras eliminar espacios laterales, debe contener **de 1 a 500 caracteres inclusive** (`ValueError` si no). Antes de esas validaciones no debe llamarse al proveedor. Para una incidencia existente y válida, si la IA devuelve una de las cuatro categorías permitidas se guarda su sugerencia y se conserva `PENDIENTE_REVISION`. Una categoría inválida no se guarda; un `OSError`/`ErrorProveedorIA` del servicio devuelve mensaje de reintento, sin alterar la incidencia ni borrar una sugerencia previa. Los reportes no modifican existencias físicas.

**Origen del esperado:** contrato de HU-03 y límites documentados en `README.md` de Semana 6; textos observables del contrato de la función. Los tests no preguntan al código qué resultado esperar.

| Técnica | Partición o límite | Entrada | Esperado | Prueba que lo cubre |
|---|---|---|---|---|
| Límite válido inferior | Longitud después de `strip()` = **1** | `"X"` | IA recibe `"X"`; `Inventario` guardado | `test_s7_descripcion_valida_se_envia_recortada[limite-inferior-1]` |
| Borde válido | Longitud = **499** | `"á" * 499` | Aceptado, conserva 499 caracteres | `[borde-499]` |
| Límite válido superior | Longitud = **500** | `"ñ" * 500` | Aceptado, conserva 500 caracteres | `[limite-superior-500]` |
| Partición válida | Espacios periféricos | `"  Orquídea  "` | IA recibe `"Orquídea"`, original intacto | `[recorta-espacios]` |
| Partición válida difícil | Tildes y apóstrofo | `"Guayacán: opción 'Trasplante'"` | Texto íntegro; clasifica sin error | `[tildes-y-apostrofo]` |
| Límite inválido inferior | Longitud **0** | `""` | `ValueError`, cero llamadas a IA | `test_s7_descripcion_invalida_lanza_value_error_sin_ia[limite-inferior-0]` |
| Partición inválida | Solo blancos | `" \t\n "` | `ValueError`, cero llamadas | `[sin-contenido-tras-strip]` |
| Límite inválido superior | Longitud **501** | `"ñ" * 501` | `ValueError`, cero llamadas | `[limite-superior-501]` |
| Partición inválida | ID no registrado | `"INC-404"` | `KeyError`, cero llamadas | `test_s7_codigo_inexistente_lanza_key_error_sin_consulta` |
| Tabla de decisión | Categoría permitida | `"Ventas"` | Guarda `Ventas`, estado pendiente | `test_s7_tabla_decision_respuesta[respuesta-permitida]` |
| Tabla de decisión | Categoría desconocida | `"Urgente"` | `None`, registro sin cambios | `[respuesta-fuera-de-catalogo]` |
| Tabla de decisión | Respuesta no textual | `None` | `None`, registro sin cambios | `[respuesta-no-textual]` |
| Tabla de decisión | Timeout | `TimeoutError` | Mensaje de reintento, categoría previa intacta | `test_s7_tabla_decision_error_proveedor_conserva_datos[servicio-timeout]` |
| Tabla de decisión | Error de formato | `ErrorProveedorIA` | Mensaje de reintento, categoría previa intacta | `[servicio-respuesta-inutilizable]` |
| Tabla de decisión | Precedencia de ID ausente | `{}` y `"INC-NO-EXISTE"` | `KeyError` antes de llamar IA | `test_s7_tabla_decision_precedencia_codigo_inexistente` |

**Tabla de decisión (condiciones combinadas y simplificación con «—» = no importa):**

| Regla | ¿ID existe? | ¿Descripción 1–500? | ¿Servicio funciona? | ¿Salida permitida? | Resultado esperado |
|---|---|---|---|---|---|
| D1 | No | — | — | — | `KeyError`; 0 llamadas IA |
| D2 | Sí | No | — | — | `ValueError`; 0 llamadas IA |
| D3a | Sí | Sí | No (`OSError`) | — | Resultado sin nueva categoría; reintentar; sin cambio |
| D3b | Sí | Sí | No (`ErrorProveedorIA`) | — | Idéntica recuperación sin cambio |
| D4 | Sí | Sí | Sí | No | `None`; mensaje categoría no permitida; sin cambio |
| D5 | Sí | Sí | Sí | Sí | Guarda etiqueta; conserva `PENDIENTE_REVISION` |

**Ambigüedades:** (a) no está definido si los 500 caracteres deben contarse como puntos Unicode, grafemas o bytes; el contrato actual cuenta caracteres de Python tras `strip()`, por eso `"ñ" * 500` es válido; (b) no se define qué hacer ante excepciones ajenas a `OSError` y `ErrorProveedorIA`; no se afirma que sean recuperables; (c) la validación de permisos de usuario no existe en esta versión en memoria: validar antes de llevar el módulo al inventario real.

### Regla C — `ProveedorOpenAI.__call__(descripcion)`

**Regla completa (oráculo técnico):** el adaptador recibe una respuesta JSON HTTP de no más de **65.536 bytes**; extrae el primer texto no vacío identificado como `output_text`, eliminando espacios periféricos. Respuestas no JSON, sin `output`, sin texto útil o mayores de 65.536 bytes generan **`ErrorProveedorIA`**; la inicialización requiere clave no vacía y lanza `ValueError` en caso contrario. Esta regla protege el adaptador; **no valida la exactitud semántica** del modelo externo. La categoría final se valida después en `_categoria_valida`.

**Origen del esperado:** límites de seguridad implementados y documentados en la Semana 6 (`MAX_BYTES_RESPUESTA` y contrato del adaptador); no consta que el cliente haya pedido explícitamente 65.536 bytes. Este valor es una decisión técnica previa, pendiente de validación en un despliegue real.

| Técnica | Partición o límite | Entrada simulada | Esperado | Prueba que lo cubre |
|---|---|---|---|---|
| Partición válida | JSON con output_text | `Inventario` | `"Inventario"` | `test_s7_proveedor_interpreta_json_valido[json-valido]` |
| Partición válida | Texto con espacios | `"  Ventas  "` | `"Ventas"` | `[texto-con-espacios]` |
| Partición válida | Fragmento de otro tipo antes | `other`, luego `output_text Interfaz` | `"Interfaz"` | `[ignora-tipos-ajenos]` |
| Partición inválida | JSON malformado | `b"{no es json}"` | `ErrorProveedorIA` | `test_s7_proveedor_rechaza_respuesta_invalida[json-invalido]` |
| Partición inválida | Clave `output` ausente | `{}` | `ErrorProveedorIA` | `[sin-output]` |
| Partición inválida | `output = null` | `{"output": null}` | `ErrorProveedorIA` | `[output-nulo]` |
| Partición inválida | Lista de salidas vacía | `{"output": []}` | `ErrorProveedorIA` | `[salida-vacia]` |
| Partición inválida | Texto solo espacios | `"  "` | `ErrorProveedorIA` | `[texto-en-blanco]` |
| Valor límite | **65.535 bytes** | JSON válido con espacios finales | `"Inventario"` | `test_s7_proveedor_limite_bytes[borde-65535]` |
| Valor límite | **65.536 bytes** | JSON válido con espacios finales | `"Inventario"` | `[limite-65536]` |
| Valor límite | **65.537 bytes** | JSON válido con espacios finales | `ErrorProveedorIA` | `[exceso-65537]` |
| Límite inválido | Clave de API con 0 caracteres | `""` | `ValueError` | `test_s7_proveedor_exige_clave_no_vacia[clave-vacia]` |
| Partición inválida | Solo espacios en clave | `"   "` | `ValueError` | `[clave-solo-espacios]` |

**Ambigüedades:** no se definió un máximo de longitud para el texto *extraído* de una respuesta JSON de hasta 65.536 bytes; no se asume tal restricción. La evaluación de la categoría del modelo depende de una IA externa real y no se certifica con esta suite de dobles de prueba.

## 2. Pruebas de la IA descartadas o corregidas

**Origen y prompt:** propuesta de esta interacción para la **Semana 7**. Consulta base del estudiante: «eres un diseñador de pruebas para software [...] desarrolla estas pruebas con el software [...] del asistente de IA para un vivero»; la IA revisó la guía y el contrato documentado en la Semana 6. Ver entradas **S7-01** y **S7-02** de `bitacora_ia.md`.

| Candidata propuesta por IA (no se incorporó sin revisar) | Decisión provisional | Por qué | Qué se implementó en su lugar |
|---|---|---|---|
| `assert _categoria_valida("Urgente") is not None` | Corregida | Contradice el catálogo, da por válida una etiqueta inventada | `assert ... is None` en `[etiqueta-no-permitida]` |
| `assert clasificar_incidencia(...).categoria_sugerida` | Descartada | Una comprobación de verdad/falsedad no demuestra la categoría exacta | Comparación explícita con `"Ventas"`, `None` y mensaje observable |
| Descripción 501 caracteres «aceptada» | Corregida | El máximo del contrato es 500 inclusive | `pytest.raises(ValueError)` en `[limite-superior-501]` |
| `assert proveedor(texto) is not None` | Corregida | Aceptaría una respuesta de categoría equivocada | `assert ... == "Inventario"` u otra categoría esperada |
| Prueba que llama a OpenAI real con API Key | Descartada | No sería unitaria, reproducible ni segura para clase | `monkeypatch` con `BytesIO` y datos sintéticos |
| `assert len(cuerpo) <= 65537` | Descartada | Verifica una variable fabricada por el propio test y no el comportamiento | Proveedor llamado con 65.536 y 65.537 bytes, observando valor o excepción |
| `pytest.approx()` para categorías de texto | Descartada | No hay cálculos decimales en estas reglas | `assert` exactos. `pytest.approx` se usará cuando exista una regla numérica decimal |

**Comprobación individual de los casos conservados:** los 39 casos parametrizados nuevos corresponden a las filas A (11), B (15) y C (13). Para cada uno se verificó: (1) esperado definido por el contrato indicado arriba; (2) afirmación exacta o excepción concreta, capaz de detectar cambios pertinentes; (3) una partición, borde, tipo inválido, precedencia o condición diferenciable. Los casos de longitud 500 y 501 **complementan** pruebas históricas con caracteres Unicode y un formato parametrizado; no sustituyen ni alteran los tests de Semanas 5–6.

**Revisión contra mutaciones observadas en copia aislada:** M1 hizo fallar etiquetas canónicas/caja mixta, M2 hizo fallar el caso de 500 caracteres y M3 hizo fallar el límite de 65.537 bytes. No se afirma que las 39 filas hayan sido sometidas individualmente a una mutación distinta. Las decisiones anteriores son propuestas del asistente que el estudiante debe cotejar con el contrato antes de asumirlas como propias.

## 3. Romper el código a propósito

| Cambio introducido (uno a la vez) | Archivo y zona | Resultado observado en copia aislada | Restitución |
|---|---|---|---|
| M1: quitar `.casefold()` de la consulta al catálogo | `app/clasificador.py`, `_categoria_valida()` | **4 failed, 7 passed** en `test_s7_categorias.py` | `git restore -- app/clasificador.py` |
| M2: cambiar `<= 500` por `< 500` | `app/clasificador.py`, validación de longitud | Falló prueba de límite `500` (ver registro de consola) | `git restore -- app/clasificador.py` |
| M3: aceptar `MAX_BYTES_RESPUESTA + 1` | `app/proveedor_openai.py`, límite del cuerpo HTTP | Falló prueba `exceso-65537` (ver registro) | `git restore -- app/proveedor_openai.py` |

**Evidencia reproducible:** `herramientas/probar_mutaciones_semana7.py` hace las tres mutaciones en secuencia, ejecuta la suite afectada y usa `git restore` después de cada una. Solo permite ejecutarse si el repositorio estaba limpio al comienzo; guarda `evidencias/semana7_mutaciones.txt`. El registro de prueba en un repositorio **temporal** se adjunta como `evidencias/semana7_mutaciones_ejemplo.txt`; **el estudiante debe ejecutar el script en su propio repositorio**, revisar que muestre `3/3` y subir su archivo de evidencia real. No dejes los errores introducidos en el código final.

## 4. Datos de prueba

**Origen:** generados sintéticamente para este ejercicio con asistencia de IA; no son registros reales, nombres de personas ni teléfonos. Datos disponibles en el fixture `tests/conftest.py` y variantes parametrizadas.

| Dato ficticio | Caso difícil y finalidad |
|---|---|
| `INC-S7-01` — faltan 12 orquídeas | Contexto de vivero e inventario |
| `INC-S7-02` — venta de cañaguate | Acentos / categoría ventas |
| `INC-S7-03` — opción `'Trasplante'` | Apóstrofo y texto de interfaz |
| `INC-S7-04` — lote de guayacán con **0** unidades | Valor cero en descripción, **no** se trata como cantidad calculada |
| `"  Orquídea  "` | Espacios exteriores recortados solo al enviar a IA |
| `"ñ" * 500` y `"ñ" * 501` | Límite Unicode inclusivo/exclusivo |
| `""`, `" \t\n "` | Vacío y blancos |
| `b"{no es json}"` | Respuesta externa malformada |

**Observaciones de calidad:** los fixtures aíslan los test; no hay conexiones a OpenAI ni datos de pacientes, clientes o usuarios reales. Las categorías propuestas por IA en pruebas se sustituyen por funciones simuladas; la precisión de un modelo real requiere pruebas de aceptación independientes.

## 5. Resultado y pasos de verificación

- Suite de referencia de Semana 6: **18 casos**.
- Nuevos casos parametrizados Semana 7: **39** (A: 11, B: 15, C: 13).
- Ejecución de referencia en copia aislada: **57 passed** mediante `python -m pytest -q`.
- Tres mutaciones probadas en una copia temporal; detectadas **3/3**, con restauración y suite final en verde. Esta observación no equivale a ejecución en tu equipo ni publicación en GitHub.
- Ejecuta en tu repositorio: `python -m pytest -v` y `python -m ruff check .`.
- Después de hacer commit de los archivos nuevos y confirmar `git status` limpio, ejecuta `python herramientas/probar_mutaciones_semana7.py`; verifica `evidencias/semana7_mutaciones.txt` y vuelve a ejecutar pytest.
- Actualiza la sección 3 con los resultados reales de tu entorno, los nombres de las pruebas y los commits, si existen diferencias.
