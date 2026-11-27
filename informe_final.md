<div class="cover-kicker">INFORME FINAL · PROYECTO INTEGRADOR</div>

# Asistente de IA para clasificar incidencias en un sistema de inventario de vivero

Estudiante: Juan Pablo Charry Herrera<br>
Programa: Ingeniería de Software · sexto semestre<br>
Asignatura: Seminario de Inteligencia Artificial Aplicada al Ciclo de Vida del Software<br>
Institución: Fundación Escuela Tecnológica de Neiva Jesús Oviedo Pérez<br>
Fecha: 2026-11-27<br>
Repositorio: [github.com/jpcharry/Asistente_IA_Vivero](https://github.com/jpcharry/Asistente_IA_Vivero)

## 1. Resumen

En el vivero pueden presentarse diferencias entre existencias registradas y físicas, fallos de ventas y problemas de interfaz que llegan como reportes sin categorizar.<br>
Se desarrolló un prototipo web que permite crear, consultar, editar, archivar y restaurar incidencias, manteniendo los datos en SQLite.<br>
El sistema propone una categoría entre Inventario, Ventas, Interfaz y Otro, pero deja la decisión final a revisión humana.<br>
Se utilizó ChatGPT para apoyar requisitos, diseño de casos, programación, revisión de seguridad, documentación y pruebas.<br>
Para la demostración se incorporó un clasificador local Naive Bayes multinomial, entrenado con 60 textos sintéticos, sin dependencia de Internet.<br>
La integración opcional con OpenAI quedó implementada, pero no se validó una clasificación remota por falta de créditos disponibles en la cuenta de API.<br>
La versión local compartida superó 87 pruebas automatizadas; este resultado prueba comportamientos programados, no una precisión estadística sobre incidencias reales.

<div class="smallprint">Fuente principal: código y pruebas de la versión local; antecedentes verificables en [README](https://github.com/jpcharry/Asistente_IA_Vivero/blob/main/README.md), [bitácora](https://github.com/jpcharry/Asistente_IA_Vivero/blob/main/bitacora_ia.md) y [pipeline público de Semana 7](https://github.com/jpcharry/Asistente_IA_Vivero/actions/runs/45041098158).</div>

<div class="pagebreak"></div>

## 2. Problema y usuario

### Contexto y necesidad

El usuario objetivo es el empleado que reporta una incidencia y la persona responsable del vivero que debe revisar la clasificación. El problema abordado no es llevar todo el inventario ni automatizar las ventas, sino ordenar los reportes relacionados con esas operaciones. Por ejemplo, si la aplicación indica 60 plantas disponibles y el conteo físico encuentra 48, el reporte necesita quedar registrado y orientarse a la categoría *Inventario*. Si falla el cierre de una venta de abono, se esperaría una sugerencia de *Ventas*.

El proyecto propone una solución para el problema de clasificación de incidencias de un vivero real llamado Vivero Alto Magdalena. La aplicación permite organizar los reportes relacionados con inventario, ventas e interfaz, consultar su estado y recibir una categoría sugerida, que el personal puede confirmar o corregir. Esta funcionalidad no altera directamente las existencias del inventario.

### Necesidad que atiende el producto

| Necesidad | Respuesta implementada | Límite actual |
|---|---|---|
| Registrar una incidencia de inventario o ventas | Formulario web con producto y descripción | No vincula un SKU o lote real del inventario |
| Encontrar casos reportados | Listado, filtros y detalle | No hay aislamiento de reportes por usuario |
| Clasificar el texto inicial | Naive Bayes local y adaptador opcional de OpenAI | La sugerencia requiere validación humana |
| Revisar o corregir la sugerencia | Categoría final y estado `VALIDADA` | No hay autenticación ni historial nominal de quién corrigió |
| Conservar los reportes | SQLite y archivado lógico | No hay respaldo automatizado de la base de datos |

### Origen y validez de los requisitos

La historia central es HU-03 (Must): «Como empleado del vivero, quiero obtener una categoría inicial sugerida por IA para identificar el área del problema sin clasificarlo manualmente». El documento de requisitos de la Semana 3 aporta otras historias y criterios de aceptación, pero sus citas de cliente fueron ejemplos simulados. No se recibió una transcripción de entrevista de 15 minutos ni constancia de aprobación de un vivero real; por tanto, no se presentan las citas como entrevistas verificadas.

Evidencias: [contrato HU-03 en README](https://github.com/jpcharry/Asistente_IA_Vivero/blob/main/README.md), [código original del clasificador](https://github.com/jpcharry/Asistente_IA_Vivero/blob/main/app/clasificador.py). Documento local de apoyo: `Charry_JuanPablo_S3_Requisitos.docx` (pendiente de publicar si se exige trazabilidad de Módulo 2).

<div class="pagebreak"></div>

## 3. La IA en el ciclo de vida

El proyecto utilizó inteligencia artificial en dos funciones diferentes. Primero, ChatGPT fue un asistente de desarrollo: propuso borradores que se revisaron con requisitos y pruebas. Segundo, el sistema en ejecución clasifica incidencias: de manera local con Naive Bayes y, opcionalmente, con un proveedor externo. No se debe confundir el uso de ChatGPT durante la construcción con el algoritmo que clasifica reportes en la versión sin conexión.

| Módulo y fase | Qué se hizo con IA | Herramienta | Evidencia | Cómo se verificó |
|---|---|---|---|---|
| 1. Fundamentos | Delimitación de una solución pequeña: clasificar, no resolver incidencias ni modificar inventario. | ChatGPT | Propuesta de Semana 2 no incorporada al repositorio público | Contraste posterior con alcance de HU-03; falta adjuntar propuesta original. |
| 2. Requisitos | Formulación de necesidades, historias, criterios Gherkin y prioridades MoSCoW. | ChatGPT | Documento local de Semana 3; [HU-03 en README](https://github.com/jpcharry/Asistente_IA_Vivero/blob/main/README.md) | Revisión de consistencia y rechazo de requerimientos sin evidencia; entrevista real pendiente. |
| 3. Diseño | Separación entre lógica de negocio, proveedor, web y persistencia; clasificación independiente del medio. | ChatGPT + revisión de código | [módulo `app/` publicado](https://github.com/jpcharry/Asistente_IA_Vivero/tree/main/app); `app/web.py`, `app/almacen_sqlite.py` locales | Inspección de dependencias y pruebas del CRUD; no se dispone de ADR formal publicado. |
| 4. Código | Contrato HU-03, implementación, refactor y ampliación a CRUD web con Naive Bayes. | ChatGPT, Python | [commit de implementación](https://github.com/jpcharry/Asistente_IA_Vivero/commit/7f877f0); archivos web locales | Pruebas primero (rojo/verde), revisión de cambios y pruebas de integración. |
| 5. Pruebas | Casos con equivalencias, límites, decisiones y datos sintéticos; mutaciones intencionales. | ChatGPT + pytest | [registro de pruebas](https://github.com/jpcharry/Asistente_IA_Vivero/blob/main/registro_pruebas.md) | 3 mutaciones detectadas en la versión de Semana 7; suite local final de 87 casos aprobados. |
| 6. Operación | Revisión de errores HTTP, credenciales, seguridad y decisión de mantener modo local. | ChatGPT, Ruff, pip-audit, GitHub Actions | [informe de seguridad](https://github.com/jpcharry/Asistente_IA_Vivero/blob/main/revision_seguridad.md), [Actions](https://github.com/jpcharry/Asistente_IA_Vivero/actions) | Confirmación de autenticación API y posterior HTTP 429; comprobación de la opción local sin clave. |

### Método de validación

No se dio por correcto un resultado solo porque lo sugirió el asistente. Los textos esperados se derivaron de las reglas declaradas, los cambios se cotejaron con el código, se ejecutó pytest y se utilizó Ruff para detectar avisos. En la fase de seguridad se revisó también lo que el linter no puede demostrar por sí solo. Las decisiones y sus límites se registran en la [bitácora de IA](https://github.com/jpcharry/Asistente_IA_Vivero/blob/main/bitacora_ia.md).

<div class="pagebreak"></div>

## 4. Verificación: lo que la IA hizo mal y cómo se encontró

### Caso 1. Citas de cliente simuladas presentadas como punto de partida

Fase: Requisitos. Qué propuso la IA: redactar necesidades con frases atribuidas a un hipotético administrador del vivero. Qué estaba mal: esas frases no correspondían a una transcripción real; tratarlas como evidencia de entrevista habría falseado la validación del problema. Cómo se detectó: cotejo entre la guía de Semana 3 y los archivos de requisitos/bitácora, que etiquetan expresamente las frases como ejemplos ficticios. Qué se hizo: mantener las necesidades como propuesta preliminar, marcar la entrevista como pendiente y no atribuir esas citas a representantes del Vivero Alto Magdalena.

Evidencia: `Charry_JuanPablo_S3_Requisitos.docx` y `Charry_JuanPablo_S3_Bitacora.docx` (locales). Commit: no se aporta un commit público de una entrevista validada; esta limitación se declara en vez de inventar uno.

### Caso 2. Convertir automáticamente una categoría desconocida en «Otro»

Fase: Código. Qué propuso la IA: que el clasificador usara una rama genérica `else` para guardar *Otro* cuando recibía una etiqueta no reconocida. Qué estaba mal: una respuesta como *Urgente* no pertenece a las cuatro categorías; convertirla silenciosamente ocultaba una salida inválida. Cómo se detectó: la prueba `test_error_categoria_invalida_se_rechaza_en_vez_de_convertirla_a_otro` falló en el primer intento (1 fallo y 13 aprobadas). Qué se hizo: validar explícitamente el catálogo y no modificar la incidencia cuando la etiqueta es inválida. Tras la corrección, las 14 pruebas iniciales pasaron.

Evidencias: [registro del intento fallido](https://github.com/jpcharry/Asistente_IA_Vivero/blob/main/evidencias/02_intento_con_error_detectado.txt), [pruebas originales](https://github.com/jpcharry/Asistente_IA_Vivero/blob/main/tests/test_clasificador.py), [commit de implementación y corrección `7f877f0`](https://github.com/jpcharry/Asistente_IA_Vivero/commit/7f877f0).

<div class="pagebreak"></div>

### Caso 3. Dar por segura una petición HTTPS por usar una URL fija

Fase: Revisión de seguridad. Qué propuso la IA: justificar la alerta `S310` de Ruff porque la URL de OpenAI estaba escrita directamente en el código. Qué estaba mal: una URL fija no prueba, por sí sola, que no se puedan seguir redirecciones hacia otros destinos; ignorar el aviso no resuelve el riesgo. Cómo se detectó: revisión del uso de `urllib.request` y análisis de los escenarios de abuso que no cubría la primera versión. Qué se hizo: restringir destinos, bloquear redirecciones, limitar el cuerpo HTTP a 65.536 bytes y añadir pruebas específicas, manteniendo la clasificación intacta ante un error.

Evidencias: [revisión de seguridad](https://github.com/jpcharry/Asistente_IA_Vivero/blob/main/revision_seguridad.md), [pruebas de seguridad](https://github.com/jpcharry/Asistente_IA_Vivero/blob/main/tests/test_seguridad.py), [commit `21f7b32`](https://github.com/jpcharry/Asistente_IA_Vivero/commit/21f7b32).

### Caso 4. Confundir una falla de conexión API con un defecto del CRUD

Fase: Operación. El formulario web mostraba «No fue posible clasificar; intente de nuevo». Hipótesis inicialmente manejadas: error de código, modelo o cuenta. Hallazgo comprobado: la variable de la clave contenía solo un carácter de control; al corregirla, la consulta autenticada de modelos respondió HTTP 200. La solicitud de clasificación pasó a devolver HTTP 429 y la cuenta mostraba saldo de API de USD 0,00. Decisión: no fingir una clasificación hecha por OpenAI y preparar un modo local gratuito, rotulado como Naive Bayes local (datos sintéticos), para sustentar el proyecto sin cargos ni Internet.

Evidencias: diagnóstico en terminal y pantalla de facturación revisados durante las pruebas locales; código `app/clasificador_local.py` y prueba `tests/test_clasificador_local.py` en la versión web aún no publicada. Límite: no se confirmó una clasificación remota satisfactoria con OpenAI.

### Lección común

Los cuatro casos muestran defectos diferentes: atribución incorrecta de evidencia, respuesta fuera de contrato, confianza excesiva en el linter y diagnóstico operativo incompleto. La revisión humana y las pruebas evitaron reportar estos resultados como funcionalidades verificadas sin respaldo.

<div class="pagebreak"></div>

## 5. Estado final del sistema

### Arquitectura implementada en la copia local de trabajo

<div class="architecture">
<div>Interfaz web<br>FastAPI + plantillas Jinja2 + HTML/CSS<br><small>Crear · listar · editar · revisar · archivar</small></div>
<div class="arrow">↓</div>
<div>Lógica de incidencias<br>Validaciones, estados, catálogo de cuatro categorías<br><small>`app/web.py` + `app/clasificador.py`</small></div>
<div class="arrow">↓</div>
<div class="architecture-row"><span>Clasificación local<br>Naive Bayes multinomial<br><small>60 ejemplos sintéticos, sin red</small></span><span>Proveedor opcional<br>Responses API de OpenAI<br><small>No validado por falta de créditos</small></span></div>
<div class="arrow">↓</div>
<div>Persistencia<br>SQLite (`app/almacen_sqlite.py`)<br><small>Incidencias, sugerencia, categoría final, estado y archivado</small></div>
</div>

El código separa las rutas web, el almacén y el clasificador. El módulo local usa tokenización de palabras, normalización de mayúsculas y tildes, conteos por categoría y suavizado de Laplace; no es un modelo generativo ni una conexión disfrazada con ChatGPT. La alternativa de OpenAI se mantiene opcional. No existe integración de escritura con la base de datos real de existencias del vivero.

### Alcance implementado frente a historias originales

| Historia | Estado verificado en el prototipo | Diferencia respecto al requisito inicial |
|---|---|---|
| HU-01 · Registrar incidencia (Must) | Parcial: alta por producto y descripción | No referencia SKU/lote ni identifica empleado autenticado. |
| HU-03 · Sugerir categoría (Must) | Implementada con modo local; OpenAI opcional no validado | No hay medición de precisión con reportes reales. |
| HU-04 · Sugerir prioridad (Must) | Pendiente | No se generan niveles Alta/Media/Baja. |
| HU-06 · Bandeja de pendientes (Must) | Parcial: listado y filtros de estado | No hay control de acceso por rol. |
| HU-07 · Corregir categoría (Must) | Parcial: elección humana de categoría final | No registra identidad de quien corrige. |

Las historias Should/Could están igualmente sujetas a su alcance concreto: lectura y filtros tienen soporte parcial; explicación, prioridad, auditoría nominativa y permisos no forman parte del incremento actual. La prioridad MoSCoW de la Semana 3 fue 5 Must de 10 historias (50 %), pero no debe confundirse con porcentaje de implementación.

Evidencias: [contrato original](https://github.com/jpcharry/Asistente_IA_Vivero/blob/main/README.md), [rutas de negocio publicadas hasta S7](https://github.com/jpcharry/Asistente_IA_Vivero/tree/main/app). Web y modelo local: pendientes de subir a `app/web.py`, `app/almacen_sqlite.py`, `app/clasificador_local.py`, `templates/` y `static/`.

<div class="pagebreak"></div>

### Pruebas, cobertura y operación demostrada

| Evidencia | Resultado | Interpretación correcta |
|---|---|---|
| Semana 5: TDD de HU-03 | 14 pruebas aprobadas | Contrato del clasificador con respuestas controladas. |
| Semana 6: revisión de seguridad | 18 pruebas aprobadas en copia de revisión | Cuatro controles adicionales; no certifica seguridad total. |
| Semana 7: diseño formal | 57 pruebas en copia de referencia; 3/3 mutaciones detectadas | La suite detecta defectos introducidos deliberadamente. |
| Versión web + modo local del 27/11 | 87 pruebas aprobadas en el ZIP verificado | Comportamiento del CRUD, validaciones y clasificador en entorno de prueba. |
| CI pública de la rama `main` | Ejecución #3 exitosa, 22/11/2026 | El flujo público corresponde a la versión publicada hasta Semana 7, no a la ampliación web local. |

La ejecución reproducida para este informe, sobre la copia entregada del proyecto web, concluyó con `87 passed in 0.84s` usando Python 3.13.5. La captura aportada del equipo del estudiante mostraba también 87 casos aprobados, además de la revisión Ruff resuelta. El informe no presenta una métrica de *coverage* porcentual porque no se ejecutó `pytest-cov`; tampoco reporta exactitud, *precision*, *recall* o matriz de confusión del Naive Bayes frente a un conjunto independiente de incidencias reales.

Evidencias: [suite y diseño S7](https://github.com/jpcharry/Asistente_IA_Vivero/blob/main/registro_pruebas.md), [CI pública #3](https://github.com/jpcharry/Asistente_IA_Vivero/actions/runs/45041098158), `ViveroIA_Evidencia_Pytest_87.txt` (registro anexo, debe subirse con el informe), `tests/test_web_vivero.py` y `tests/test_clasificador_local.py` (versión local).

### Funciones demostrables y pendientes

Demostrables: registrar y editar reportes; listar y filtrar; visualizar detalle; archivar/restaurar; clasificar localmente sin clave ni red; aceptar/corregir la categoría; conservar datos en SQLite; ejecutar pytest y Ruff. Fuera del incremento: catálogo de productos y movimientos del inventario, conexión a un sistema POS real, roles de acceso, respaldo automático, explicación probabilística, prioridades, auditoría de cambios por usuario y entrenamiento/evaluación con reportes reales. La API de OpenAI no se considera funcionalmente validada hasta superar una solicitud auténtica de clasificación.

### Riesgos de operación pendientes

- El servidor se utiliza localmente; `https_only=False` y la clave de sesión generada en arranque son decisiones de prototipo, no configuración de producción.
- No existe autenticación de usuarios; la revisión humana es un paso funcional, no una autorización basada en identidad.
- La base de datos SQLite no debe publicarse si contiene información operativa del vivero. Las credenciales solo se introducen como variables de entorno y no deben registrarse en Git.
- El conjunto sintético puede contener sesgos de vocabulario; hay que evaluar el modelo con incidencias reales anonimizadas antes de sugerir su uso operativo.

<div class="pagebreak"></div>

## 6. Reflexión ética y legal

| Principio | Decisión en el proyecto | Evidencia o límite |
|---|---|---|
| Datos personales (Ley 1581 de 2012) | Pruebas con plantas, incidentes y nombres ficticios; sin personas identificables. No almacenar claves en el repositorio. | [fixture de datos S7](https://github.com/jpcharry/Asistente_IA_Vivero/blob/main/tests/conftest.py); `.env` excluido en `.gitignore`. |
| Sesgo | Se declara que el modelo fue entrenado con 60 ejemplos sintéticos y puede equivocarse al recibir expresiones nuevas. | `app/clasificador_local.py` y `tests/test_clasificador_local.py` (pendientes de publicar). |
| Transparencia | La interfaz distingue «Clasificar localmente» de «Clasificar con OpenAI» y guarda qué modelo realizó la sugerencia. | `app/web.py` y plantilla `templates/detalle.html` de la copia local. |
| Responsabilidad | La salida es una sugerencia; una persona elige la categoría final. La IA no ajusta existencias ni cierra ventas. | [contrato HU-03](https://github.com/jpcharry/Asistente_IA_Vivero/blob/main/README.md) y `app/almacen_sqlite.py`. |
| Propiedad intelectual y uso de IA | Se atribuye la asistencia de ChatGPT, se documentan correcciones y se evita publicar claves. No se declara una licencia abierta que el repositorio no contenga. | [bitácora](https://github.com/jpcharry/Asistente_IA_Vivero/blob/main/bitacora_ia.md), [README](https://github.com/jpcharry/Asistente_IA_Vivero/blob/main/README.md). |

### Dilema principal

La decisión más relevante fue no presentar una sugerencia automática como una decisión empresarial confirmada. El clasificador local podía devolver una categoría para una descripción escrita por un empleado, pero esa salida no demuestra por sí misma que la incidencia esté bien clasificada. Para evitar conclusiones excesivas se separó la sugerencia de la categoría validada, se hizo visible el origen del modelo y se impidió que la IA alterara existencias o ventas. Asimismo, al no contar con saldo en la API de OpenAI, se optó por un modelo local transparente en lugar de simular un resultado remoto. Esto facilita la demostración académica, aunque no reemplaza la validación con una organización real ni la evaluación de sesgos y desempeño.

Observación legal: la referencia a la Ley 1581 de 2012 orienta el cuidado de datos personales; no equivale a una auditoría de cumplimiento normativo del sistema completo. Cualquier despliegue real requeriría definir responsables, políticas de datos, acceso, seguridad y retención.

<div class="pagebreak"></div>

## 7. Aprendizajes

El desarrollo permitió pasar de una historia de usuario a una función con contrato comprobable, pruebas antes del código y evidencia en Git. También mostró la diferencia entre tener muchas pruebas aprobadas y demostrar que un modelo clasifica bien casos nuevos. Las mutaciones de la Semana 7 fueron especialmente útiles: si una prueba no falla cuando se modifica deliberadamente una regla, debe revisarse su capacidad para detectar defectos.

La confianza excesiva en la IA apareció en tres puntos: utilizar frases de entrevista simuladas como si validaran necesidades, aceptar un `else` que convertía salidas inválidas en *Otro* y considerar suficiente una anotación de Ruff para resolver un problema de redirecciones. Otro aprendizaje surgió al conectar OpenAI: un error de configuración de la clave y, más tarde, la falta de créditos ocasionaron fallas distintas que requerían diagnósticos distintos. Por eso se conservó la separación entre el clasificador, el proveedor y la aplicación web.

En una siguiente versión, primero validaría las historias y la prioridad con un responsable real del vivero, recopilaría reportes anonimizados, construiría una partición independiente de evaluación para el modelo y definiría una política de acceso y registro de cambios. También prepararía la documentación y los enlaces de evidencia durante cada incremento, no solamente al final.

## 8. Anexos y trazabilidad

### Evidencia pública que puede revisar el docente

- [Repositorio principal](https://github.com/jpcharry/Asistente_IA_Vivero) y [README de las Semanas 5–7](https://github.com/jpcharry/Asistente_IA_Vivero/blob/main/README.md).
- [Bitácora de uso de IA](https://github.com/jpcharry/Asistente_IA_Vivero/blob/main/bitacora_ia.md).
- [Informe de seguridad de la Semana 6](https://github.com/jpcharry/Asistente_IA_Vivero/blob/main/revision_seguridad.md) y [commit correctivo](https://github.com/jpcharry/Asistente_IA_Vivero/commit/21f7b32).
- [Registro formal de la Semana 7](https://github.com/jpcharry/Asistente_IA_Vivero/blob/main/registro_pruebas.md), [pruebas](https://github.com/jpcharry/Asistente_IA_Vivero/tree/main/tests) y [automatización](https://github.com/jpcharry/Asistente_IA_Vivero/actions/runs/45041098158).

### Evidencia local por incorporar al repositorio antes de entregar

1. `app/web.py`, `app/almacen_sqlite.py`, `app/clasificador_local.py`, `templates/`, `static/` y `requirements_web.txt`.
2. `tests/test_web_vivero.py` y `tests/test_clasificador_local.py`; archivo adjunto `ViveroIA_Evidencia_Pytest_87.txt`.
3. `Charry_JuanPablo_S3_Requisitos.docx` y propuesta de la Semana 2, si se conserva el permiso de publicación.
4. Documento de diseño o ADR, si existe; de lo contrario, registrar expresamente que no se elaboró.
5. `informe_final.md` (este contenido) y su versión PDF.
