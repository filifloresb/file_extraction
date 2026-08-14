import json
from datetime import datetime, timezone
from pathlib import Path

from config import (
    EXPEDIENTE_ID,
    EXTRACTION_SCHEMA,
    INPUT_COST_PER_MILLION,
    MODEL,
    MODULO,
    OUTPUT_COST_PER_MILLION,
    PROMPT_VERSION,
)


EXTRACTION_PROMPT_PATH = Path(
    "prompts/extraccion_autoridades_v1.0.txt"
)


def query_extraction(client, document_text):
    """Solicita a Gemini la salida JSON cruda de la Parte A."""

    prompt = EXTRACTION_PROMPT_PATH.read_text(encoding="utf-8")
    prompt = prompt.replace(
        "{{DOCUMENT_TEXT}}",
        document_text,
    )

    interaction = client.interactions.create(
        model=MODEL,
        input=prompt,
        store=False,
        response_format={
            "type": "text",
            "mime_type": "application/json",
            "schema": EXTRACTION_SCHEMA,
        },
    )

    return json.loads(interaction.output_text), interaction


# Umbrales definidos por el ejercicio.
CRITICAL_FIELDS = {
    "autoridad_emisora",
    "numero_oficio",
    "tipo_requerimiento",
    "titular_referido",
}

IMPORTANT_FIELDS = {
    "fecha_emision",
    "fecha_recepcion",
    "urgencia_declarada",
    "fecha_limite_respuesta",
    "periodo_solicitado_inicio",
    "periodo_solicitado_fin",
    "rfc_referido",
}


def get_threshold(field_name):
    """Devuelve el umbral correspondiente a cada campo."""

    if field_name in CRITICAL_FIELDS:
        return 0.85

    if field_name in IMPORTANT_FIELDS:
        return 0.75

    return 0.65


def build_extraction_output(
    extraction_result,
    interaction,
    processing_time,
):
    """Agrega metadatos y métricas a la salida de la Parte A."""

    fields = extraction_result["campos"]
    confidences = [
        field["confidence"]
        for field in fields.values()
    ]

    fields_below_threshold = sum(
        field["confidence"] < get_threshold(field_name)
        for field_name, field in fields.items()
    )

    usage = interaction.usage
    input_tokens = getattr(
        usage,
        "total_input_tokens",
        0,
    ) or 0
    output_tokens = getattr(
        usage,
        "total_output_tokens",
        0,
    ) or 0
    thought_tokens = getattr(
        usage,
        "total_thought_tokens",
        0,
    ) or 0

    cost = (
        input_tokens * INPUT_COST_PER_MILLION
        + (output_tokens + thought_tokens)
        * OUTPUT_COST_PER_MILLION
    ) / 1_000_000

    supervision = extraction_result["nivel_supervision"]
    status = (
        "completado"
        if supervision == "automatico"
        else "revision_humana"
    )

    return {
        "expediente_id": EXPEDIENTE_ID,
        "modulo": MODULO,
        "timestamp": datetime.now(timezone.utc)
        .isoformat()
        .replace("+00:00", "Z"),
        "estado": status,
        "campos": fields,
        "alertas": extraction_result["alertas"],
        "nivel_supervision": supervision,
        "razon_supervision": extraction_result[
            "razon_supervision"
        ],
        "metricas": {
            "confidence_promedio": round(
                sum(confidences) / len(confidences),
                4,
            ),
            "campos_bajo_umbral": fields_below_threshold,
            "tiempo_procesamiento_seg": round(
                processing_time,
                3,
            ),
            "tokens_input": input_tokens,
            "tokens_output": output_tokens,
            "costo_usd": round(cost, 6),
        },
        "auditoria": {
            "modelo_llm": MODEL,
            "version_prompt": PROMPT_VERSION,
        },
    }
