# Parte C — Evaluación

## Errores encontrados

Se encontraron los siguientes errores al comparar el JSON de ejemplo con el contenido del documento y las reglas del ejercicio:

- **`numero_oficio`:** el número de oficio tiene espacios irregulares, pero no se identificó ninguna irregularidad ni se generó una alerta.
- **`tipo_requerimiento`:** se asignó como `administrativo`, a pesar de que explícitamente se habla de prevención de lavado de dinero, por lo que debería clasificarse como `PLD`.
- **`urgencia_declarada`:** el valor es incorrecto. En el documento aparece explícitamente:
  > "Se solicita respuesta a la brevedad posible, considerando la naturaleza URGENTE del presente requerimiento".
  
  Por lo tanto, la urgencia debería ser `alta`.
- **`fecha_limite_respuesta`:** el valor `null` es correcto, pero `fuente_fragmento` también aparece como `null`, cuando pudo haberse extraído directamente del texto:
  > "No se establece fecha límite específica en el presente instrumento".
- **`rfc_referido`:** el RFC se encuentra con guiones. Sin embargo, las reglas indican explícitamente que el RFC extraído debe cumplir con el formato de persona física sin guiones: **4 letras + 6 dígitos + 3 alfanuméricos**. Si contiene guiones, se considera un error de formato y debe generarse una alerta.
- **`funcionario_firma`:** aparece como `"No identificado"`, pero debería ser `null`, ya que el nombre del funcionario no aparece de forma legible en el texto. Lo mismo aplica para `fuente_fragmento`, que también debería ser `null`. La descripción del campo establece que debe contener el nombre del funcionario que firma únicamente si es legible.

También existen errores en **`alertas`**, ya que el arreglo aparece vacío cuando debieron identificarse inconsistencias como:

```json
"alertas": [
  "Número de oficio con espacios o estructura irregular.",
  "Variación menor en el nombre del titular (presencia/ausencia de tildes).",
  "Urgencia declarada alta pero sin fecha límite especificada."
]
```

Además, las instrucciones del ejercicio establecen explícitamente que:

> "Si urgencia_declarada es alta y fecha_limite_respuesta es null, se genera alerta indicando que la urgencia es declarada pero sin fecha límite explícita — la decisión queda a revisión humana".

Por último, el `nivel_supervision` debería ser `revision_completa`. Con mi forma de procesamiento se encontraron campos críticos por debajo del umbral, específicamente `numero_oficio`, que obtuvo una confianza de 0.80, inferior al umbral de 0.85 definido para campos críticos.

## Mejoras propuestas

Se propone analizar y mejorar el prompt utilizado para la extracción de campos, principalmente en las reglas relacionadas con formatos, alertas, valores nulos y nivel de supervisión.

Además, se propone realizar validaciones adicionales mediante un script de Python que confirme directamente algunos campos contra el texto extraído del PDF. Esto permitiría validar de forma determinística formatos como RFC, número de oficio y fechas, además de comprobar algunas reglas de alertas y supervisión.

## Plan de pruebas

Se realizarán pruebas con distintos casos para comprobar el comportamiento de la solución:

- Campos correctamente identificados.
- Número de oficio o RFC con formatos irregulares.
- Campos que no aparezcan en el documento.
- Campos ilegibles.
- Urgencia alta sin fecha límite.
- Campos críticos con confianza menor al umbral.

En cada caso se revisará que el valor extraído, la evidencia, las alertas y el nivel de supervisión sean consistentes con las reglas definidas.

## Métricas operativas

Para la ejecución realizada se obtuvieron las siguientes métricas:

| Métrica | Resultado |
|---|---|
| Confianza promedio | 0.8933 |
| Campos bajo umbral | 2 |
| Tiempo de procesamiento | 22.144 s |
| Tokens de entrada | 2,581 |
| Tokens de salida | 1,285 |
| Costo estimado | USD 0.040644 |