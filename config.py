# Estos son los documentos que formarán nuestra base de conocimiento RAG.
REFERENCE_DOCS = [
    "archivos/politica_clasificacion_v1.0.pdf",
    "archivos/procedimiento_pld_v2.1.pdf",
    "archivos/matriz_enrutamiento.pdf",
]

ENV_FILE = ".env"
MODEL = "gemini-3.6-flash"
EXPEDIENTE_ID = "4NG3L4165"
MODULO = "atencion_autoridades_v1"
PROMPT_VERSION = "extraccion_autoridades_v1.0"

# Precio estándar de Gemini 3.6 Flash por millón de tokens.
INPUT_COST_PER_MILLION = 1.50
OUTPUT_COST_PER_MILLION = 7.50


FIELD_SCHEMA = {
    "type": "object",
    "properties": {
        "valor": {
            "anyOf": [
                {"type": "string"},
                {"type": "null"},
            ]
        },
        "confidence": {
            "type": "number",
            "enum": [0.0, 0.30, 0.60, 0.80, 0.90, 0.95],
        },
        "fuente_pagina": {
            "anyOf": [
                {"type": "integer"},
                {"type": "null"},
            ]
        },
        "fuente_fragmento": {
            "anyOf": [
                {"type": "string", "maxLength": 150},
                {"type": "null"},
            ]
        },
    },
    "required": [
        "valor",
        "confidence",
        "fuente_pagina",
        "fuente_fragmento",
    ],
    "additionalProperties": False,
}


EXTRACTION_FIELDS = [
    "autoridad_emisora",
    "numero_oficio",
    "tipo_requerimiento",
    "titular_referido",
    "fecha_emision",
    "fecha_recepcion",
    "urgencia_declarada",
    "fecha_limite_respuesta",
    "periodo_solicitado_inicio",
    "periodo_solicitado_fin",
    "rfc_referido",
    "area_destino_respuesta",
    "correo_contacto",
    "funcionario_firma",
    "cargo_funcionario",
]


# Salida cruda de Gemini para la Parte A. Las validaciones deterministas
# pueden aplicarse después, sin cambiar esta llamada al modelo.
EXTRACTION_SCHEMA = {
    "type": "object",
    "properties": {
        "campos": {
            "type": "object",
            "properties": {
                field_name: FIELD_SCHEMA
                for field_name in EXTRACTION_FIELDS
            },
            "required": EXTRACTION_FIELDS,
            "additionalProperties": False,
        },
        "alertas": {
            "type": "array",
            "items": {"type": "string"},
        },
        "nivel_supervision": {
            "type": "string",
            "enum": [
                "automatico",
                "revision_simplificada",
                "revision_completa",
            ],
        },
        "razon_supervision": {"type": "string"},
    },
    "required": [
        "campos",
        "alertas",
        "nivel_supervision",
        "razon_supervision",
    ],
    "additionalProperties": False,
}




# Documentación:
# https://ai.google.dev/gemini-api/docs/structured-output
#
# Structured Output obliga a Gemini a devolver JSON
# siguiendo esta estructura.
#
# Además coincide con el esquema requerido
# por la Parte B del ejercicio.
RAG_SCHEMA = {

    "type": "object",

    "properties": {

        "respuesta": {
            "type": "string",
            "description":
                "Conclusión respaldada exclusivamente "
                "por la documentación recuperada.",
        },

        "documentos_consultados": {
            "type": "array",
            "items": {
                "type": "string"
            },
            "description":
                "Documentos que realmente respaldaron "
                "la conclusión.",
        },

        "fragmentos_utilizados": {
            "type": "array",
            "items": {
                "type": "string"
            },
            "description":
                "Fragmentos textuales exactos "
                "recuperados de la base documental.",
        },

        "confidence": {
            "type": "number",
            "minimum": 0.0,
            "maximum": 1.0,
            "description":
                "Confianza en que la conclusión está "
                "respaldada por la evidencia recuperada.",
        },
    },

    "required": [
        "respuesta",
        "documentos_consultados",
        "fragmentos_utilizados",
        "confidence",
    ],

    "additionalProperties": False,
}
