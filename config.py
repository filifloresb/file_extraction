# Estos son los documentos que formarán nuestra base de conocimiento RAG.
REFERENCE_DOCS = [
    "Archivos/politica_clasificacion_v1.0.pdf",
    "Archivos/procedimiento_pld_v2.1.pdf",
    "Archivos/matriz_enrutamiento.pdf",
]

ENV_FILE = ".env"
MODEL = "gemini-3.6-flash"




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