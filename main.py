import json
import logging
import os
import time
from pathlib import Path
from dotenv import load_dotenv
import pdfplumber
from google import genai
from extraccion import (
    build_extraction_output,
    query_extraction,
)
from pdf_utils import extract_stamp
from rag_core import setupRAG, queryRAG


OFFICE_PATH = Path("archivos/Oficio_no_8847.pdf")
EXTRACTION_OUTPUT_PATH = Path("resultados/output.json")
RAG_OUTPUT_PATH = Path("resultados/output_rag.json")

# Documentación:
# https://saurabh-kumar.com/python-dotenv/
# load_dotenv() carga las variables definidas en .env al entorno de Python.
load_dotenv()


# Documentación:
# https://googleapis.github.io/python-genai/
# genai.Client() detecta automáticamente GEMINI_API_KEY desde las variables de entorno.
client = genai.Client()


# CITATIONS=true muestra las citas devueltas por File Search.
# Si no se define, se omiten para mantener limpia la salida.
citations_enabled = (
    os.getenv("CITATIONS", "false").lower() == "true"
)


# Documentación:
# https://docs.python.org/3/library/json.html
#
# Guarda los resultados con acentos y formato legible.
def save_json(output_path, result):

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path.write_text(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )

# Documentación:
# https://docs.python.org/3/library/__main__.html
#
# main() concentra el flujo del programa.
def main():

    try:

        # Primero procesamos únicamente
        # el oficio que queremos analizar.
        with pdfplumber.open(
            OFFICE_PATH
        ) as pdf:

            document_text = extract_stamp(pdf)


        # Parte A: Gemini extrae los campos del oficio
        # usando el prompt versionado y Structured Output.
        extraction_start = time.perf_counter()

        extraction_result, extraction_interaction = query_extraction(
            client=client,
            document_text=document_text,
        )

        extraction_time = (
            time.perf_counter() - extraction_start
        )

        extraction_result = build_extraction_output(
            extraction_result=extraction_result,
            interaction=extraction_interaction,
            processing_time=extraction_time,
        )


        # Obtiene el Store existente o,
        # en la primera ejecución, crea uno.
        store_name = setupRAG(client)
        #testFileSearchCitations(store_name)

        # Ejecutamos la consulta RAG.
        rag_result, citations = queryRAG(
            document_text=document_text,
            store_name=store_name,
            client=client,
            include_citations=citations_enabled,
        )


        # Guardamos los dos entregables JSON.
        save_json(
            EXTRACTION_OUTPUT_PATH,
            extraction_result,
        )

        save_json(
            RAG_OUTPUT_PATH,
            rag_result,
        )


        print("\nRESULTADO EXTRACCIÓN:")

        print(
            json.dumps(
                extraction_result,
                ensure_ascii=False,
                indent=2,
            )
        )


        print("\nRESULTADO RAG:")

        print(
            json.dumps(
                rag_result,
                ensure_ascii=False,
                indent=2
            )
        )


        if citations_enabled:

            print(
                "\nCITAS DEVUELTAS "
                "POR FILE SEARCH:"
            )

            print(
                json.dumps(
                    citations,
                    ensure_ascii=False,
                    indent=2
                )
            )


        print("\nArchivos generados:")
        print(f"- {EXTRACTION_OUTPUT_PATH}")
        print(f"- {RAG_OUTPUT_PATH}")


    except Exception:

        # Documentación:
        # https://docs.python.org/3/library/logging.html
        #
        # logging.exception imprime el error
        # junto con el traceback completo.
        logging.exception(
            "Error procesando el oficio o el RAG"
        )

# Documentación:
# https://docs.python.org/3/library/__main__.html
#
# Evita que main() se ejecute si este archivo
# es importado desde otro módulo.
if __name__ == "__main__":
    main()
