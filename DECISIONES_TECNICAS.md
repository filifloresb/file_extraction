# Decisiones técnicas

## Arquitectura de la solución

La solución se diseñó como un script local de Python con un único punto de entrada, `main.py`. El programa procesa el oficio una sola vez y realiza dos llamadas independientes a Gemini porque cada parte tiene un objetivo y un contrato de salida diferente:

1. **Extracción estructurada (Parte A):** identifica los campos del oficio, su evidencia textual, alertas y nivel de supervisión. Genera `resultados/output.json`.
2. **Consulta documental RAG (Parte B):** combina el oficio con documentación normativa recuperada mediante File Search para justificar la clasificación, el área responsable y las reglas de escalamiento. Genera `resultados/output_rag.json`.

El código se separó por responsabilidad. `pdf_utils.py` extrae el contenido del PDF; `extraccion.py` ejecuta la Parte A y construye sus metadatos y métricas; `rag_core.py` administra el File Search Store y ejecuta la Parte B; `config.py` concentra rutas, modelo, costos y esquemas JSON. Los prompts se mantienen como archivos de texto independientes para facilitar su revisión y versionamiento.

## Modelo utilizado

Se utiliza `gemini-3.6-flash` mediante el SDK oficial `google-genai`. Se eligió por su soporte para documentos, Structured Output y File Search en una misma plataforma. El cliente obtiene `GEMINI_API_KEY` desde un archivo `.env`, por lo que la solución puede ejecutarse localmente con las credenciales del evaluador y no depende de infraestructura propia.

La auditoría registra el modelo y la versión del prompt. El costo estimado de la Parte A se calcula a partir de los tokens reportados por la API y de las tarifas configuradas para el modelo.

## Estrategia de prompting

La Parte A utiliza extracción estructurada con evidencia textual. El prompt:

- restringe al modelo al contenido del oficio;
- define los campos y valores permitidos;
- solicita `confidence` en una escala discreta;
- exige página y fragmento textual para cada valor;
- describe los umbrales de supervisión;
- trata explícitamente los cuatro casos borde: número de oficio irregular, variación del nombre, RFC con formatos distintos y urgencia sin fecha límite.

Inicialmente se consideró permitir valores libres de confianza, pero se descartó porque producía puntuaciones arbitrarias difíciles de comparar. La escala discreta vuelve la salida más consistente y explicable.

La Parte B instruye al modelo a utilizar exclusivamente la documentación recuperada mediante File Search. Solicita una conclusión breve, los documentos consultados, los fragmentos utilizados y un nivel de confianza. Si la evidencia no es suficiente, el prompt exige declararlo y devolver vacías las listas de evidencia.

Ambas llamadas utilizan JSON Schema mediante Structured Output. Esto reduce errores de formato y garantiza que las propiedades obligatorias estén presentes, aunque no sustituye la validación semántica de los valores.

## Validaciones y métricas implementadas

La solución implementa las siguientes validaciones y controles:

- Verificación de existencia de los tres documentos antes de crear el File Search Store.
- Esquemas JSON cerrados, con propiedades requeridas y sin campos adicionales.
- Valores discretos permitidos para `confidence` en la extracción.
- Longitud máxima de 150 caracteres para `fuente_fragmento`.
- Cálculo en Python de `confidence_promedio` y `campos_bajo_umbral` usando los umbrales definidos para campos críticos, importantes y de contexto.
- Generación automática de timestamp UTC, estado, duración, tokens, costo estimado y datos de auditoría.
- Persistencia de las salidas como JSON válido con codificación UTF-8.

Las reglas de normalización, alertas y nivel de supervisión están actualmente descritas en el prompt y reflejadas en la salida estructurada. Como siguiente endurecimiento, estas decisiones deberán recalcularse y verificarse de forma determinista en Python antes de permitir que un expediente avance.

## Diseño del componente RAG

Los documentos `politica_clasificacion_v1.0.pdf`, `procedimiento_pld_v2.1.pdf` y `matriz_enrutamiento.pdf` se cargan en un File Search Store. Gemini se encarga de fragmentarlos, generar embeddings e indexarlos. El identificador del Store se guarda en `.env` para evitar crear e indexar nuevamente los documentos en cada ejecución.

En la consulta RAG se envía el texto del oficio porque la documentación contiene las reglas, pero no el caso que debe clasificarse. File Search recupera los fragmentos normativos relacionados y Gemini genera el JSON de la Parte B. Las citations técnicas pueden activarse con `CITATIONS=true`; se omiten por defecto porque no forman parte del esquema solicitado y la API no siempre incluye annotations en respuestas con Structured Output.

## Manejo de errores

El flujo principal está protegido con manejo de excepciones y registra el traceback para facilitar el diagnóstico. También se detectan archivos normativos faltantes antes de consumir la API. Las operaciones de indexación se esperan hasta que Gemini informa su finalización. Solo se escriben los resultados después de completar correctamente ambas llamadas, evitando presentar una ejecución parcial como completa.

## Limitaciones conocidas y mejoras futuras

- La extracción de texto se adaptó a las rotaciones observadas en el oficio de prueba; otros diseños, PDFs escaneados o sellos con rotaciones diferentes podrían requerir OCR y una estrategia más general.
- El nivel de supervisión y las alertas todavía dependen parcialmente del razonamiento del modelo. Se recomienda recalcularlos mediante reglas Python y comparar el resultado contra la propuesta del LLM.
- Los fragmentos declarados por el RAG no se cotejan automáticamente contra las citations devueltas por la API. Una mejora sería rechazar o reducir la confianza cuando no exista evidencia verificable.
- El costo es una estimación basada en tarifas configuradas y puede requerir actualización si cambia el precio del modelo o el plan de consumo.
- El File Search Store se reutiliza por identificador, pero no se valida automáticamente que sus documentos coincidan con la versión local más reciente.
- Para producción se añadirían pruebas unitarias, validación formal de fechas y RFC, reintentos con límite, logs estructurados y manejo explícito de una salida con estado `error`.
