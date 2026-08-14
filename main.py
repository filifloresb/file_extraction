import json
import logging
from dotenv import load_dotenv
import pdfplumber
from pdfplumber.ctm import CTM
from google import genai
from pdf_utils import extract_stamp
from rag_core import setupRAG, queryRAG
from config import MODEL

# Documentación:
# https://saurabh-kumar.com/python-dotenv/
# load_dotenv() carga las variables definidas en .env al entorno de Python.
load_dotenv()


# Documentación:
# https://googleapis.github.io/python-genai/
# genai.Client() detecta automáticamente GEMINI_API_KEY desde las variables de entorno.
client = genai.Client()

# Documentación:
# https://docs.python.org/3/library/__main__.html
#
# main() concentra el flujo del programa.
def main():

    try:

        # Primero procesamos únicamente
        # el oficio que queremos analizar.
        with pdfplumber.open(
            "Archivos/Oficio_no_8847.pdf"
        ) as pdf:

            document_text = extract_stamp(pdf)


        # Obtiene el Store existente o,
        # en la primera ejecución, crea uno.
        store_name = setupRAG()
        #testFileSearchCitations(store_name)

        # Ejecutamos la consulta RAG.
        rag_result, citations = queryRAG(
            document_text=document_text,
            store_name=store_name,
        )


        # Documentación:
        # https://docs.python.org/3/library/json.html
        #
        # ensure_ascii=False conserva correctamente
        # acentos y caracteres en español.
        print("\nRESULTADO RAG:")

        print(
            json.dumps(
                rag_result,
                ensure_ascii=False,
                indent=2
            )
        )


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
# https://ai.google.dev/gemini-api/docs/file-search#citations
#
# Prueba mínima de File Search SIN Structured Output.
# Su único propósito es comprobar si Gemini devuelve file_citation
# cuando la respuesta es texto normal.
def testFileSearchCitations(store_name):

    interaction = client.interactions.create(
        model=MODEL,

        input=(
            "Según la documentación disponible, "
            "¿a qué área debe canalizarse un requerimiento PLD?"
        ),

        tools=[
            {
                "type": "file_search",
                "file_search_store_names": [
                    store_name
                ],
            }
        ],
    )

    print("\nPRUEBA DE CITATIONS:")

    for step in interaction.steps:

        if step.type == "model_output":

            for content in step.content:

                print("\nRESPUESTA:")
                print(content.text)

                print("\nANNOTATIONS:")
                print(content.annotations)

# Documentación:
# https://docs.python.org/3/library/__main__.html
#
# Evita que main() se ejecute si este archivo
# es importado desde otro módulo.
if __name__ == "__main__":
    main()