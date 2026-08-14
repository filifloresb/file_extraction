import os
from pathlib import Path
from google import genai
import time
import json
from dotenv import load_dotenv, set_key
from config import RAG_SCHEMA, REFERENCE_DOCS, ENV_FILE, MODEL
from main import client



# Documentación:
# https://ai.google.dev/gemini-api/docs/file-search
#
# File Search Store:
# - recibe nuestros PDFs normativos
# - Google los divide en chunks
# - crea embeddings
# - los indexa
#
# Solo creamos el Store la primera vez.
# Después reutilizamos su nombre guardado en .env.
def setupRAG():

    existing_store = os.getenv("FILE_SEARCH_STORE")

    if existing_store:
        print(
            f"Usando File Search Store existente: "
            f"{existing_store}"
        )

        return existing_store


    # Documentación:
    # https://docs.python.org/3/library/pathlib.html
    #
    # Verificamos antes de llamar a Gemini que realmente
    # existan los tres archivos normativos.
    for file_name in REFERENCE_DOCS:

        if not Path(file_name).exists():
            raise FileNotFoundError(
                f"No encontré {file_name}"
            )


    # Documentación:
    # https://ai.google.dev/gemini-api/docs/file-search#file-search-stores
    #
    # Creamos el contenedor donde Gemini almacenará
    # los embeddings de nuestros documentos.
    file_search_store = client.file_search_stores.create(
        config={
            "display_name": "normativa-atencion-autoridades",

            # Documentación:
            # https://ai.google.dev/gemini-api/docs/file-search
            #
            # gemini-embedding-001 genera embeddings de texto.
            # Nuestros documentos normativos son esencialmente texto.
            "embedding_model":
                "models/gemini-embedding-001",
        }
    )

    print(
        f"Store creado: {file_search_store.name}"
    )


    # Documentación:
    # https://ai.google.dev/gemini-api/docs/file-search#directly-upload-to-file-search-store
    #
    # Subimos cada PDF directamente al Store.
    # Gemini lo procesa, fragmenta e indexa automáticamente.
    for file_name in REFERENCE_DOCS:

        print(f"Indexando {file_name}...")

        operation = (
            client.file_search_stores
            .upload_to_file_search_store(
                file=file_name,
                file_search_store_name=
                    file_search_store.name,
                config={
                    "display_name": file_name,
                },
            )
        )


        # Documentación:
        # https://ai.google.dev/gemini-api/docs/file-search
        #
        # La indexación es una operación asíncrona.
        # Esperamos hasta que Gemini indique que terminó.
        while not operation.done:

            time.sleep(2)

            operation = client.operations.get(
                operation
            )

        print(f"Listo: {file_name}")


    # Documentación:
    # https://saurabh-kumar.com/python-dotenv/
    #
    # Guardamos el identificador del Store.
    # De esta forma NO volvemos a indexar los PDFs
    # cada vez que ejecutemos el programa.
    set_key(
        ENV_FILE,
        "FILE_SEARCH_STORE",
        file_search_store.name
    )

    os.environ[
        "FILE_SEARCH_STORE"
    ] = file_search_store.name

    print(
        "FILE_SEARCH_STORE guardado en .env"
    )

    return file_search_store.name


# Documentación:
# https://ai.google.dev/gemini-api/docs/file-search
#
# Aquí ocurre Retrieval + Generation:
#
# 1. Le damos el oficio como consulta.
# 2. File Search busca semánticamente en los 3 PDFs.
# 3. Gemini recibe los fragmentos encontrados.
# 4. Gemini genera la conclusión.
def queryRAG(document_text, store_name):

    rag_prompt = f"""
Eres un sistema de consulta documental para
requerimientos de autoridades.

Usa EXCLUSIVAMENTE la documentación recuperada
mediante File Search.

No uses conocimiento externo.
No inventes reglas.

A partir del oficio proporcionado, determina:

1. Qué clasificación corresponde al requerimiento.
2. Qué área interna del banco debe atenderlo.
3. Si la documentación establece alguna regla de
   escalamiento o revisión humana aplicable.

Reglas para la salida:

- respuesta:
  conclusión breve que incluya clasificación,
  área interna y escalamiento.

- documentos_consultados:
  incluye solamente documentos que realmente
  respaldaron la respuesta.

- fragmentos_utilizados:
  copia fragmentos textuales de la documentación
  recuperada que respalden la conclusión.

- confidence:
    0.95 si existen varias evidencias directas
         y consistentes.
    0.80 si existe una evidencia directa suficiente.
    0.60 si la evidencia es parcial o ambigua.
    0.30 si la evidencia es insuficiente.
    0.00 si no existe evidencia.

Si la documentación recuperada no permite responder,
indica "evidencia insuficiente".

OFICIO:

{document_text}
"""


    # Documentación:
    # https://ai.google.dev/gemini-api/docs/file-search
    #
    # tools=[file_search] conecta esta interacción
    # con nuestro Store normativo.
    #
    # response_format fuerza el JSON definido arriba.
    interaction = client.interactions.create(

        model=MODEL,

        input=rag_prompt,


        # Documentación:
        # https://ai.google.dev/gemini-api/docs/interactions-overview#data-storage-and-retention
        #
        # No necesitamos conservar esta conversación
        # para una llamada posterior, así que desactivamos
        # el almacenamiento del Interaction.
        store=False,


        tools=[
            {
                "type": "file_search",
                "file_search_store_names": [
                    store_name
                ],
            }
        ],


        # Documentación:
        # https://ai.google.dev/gemini-api/docs/structured-output
        #
        # Gemini 3 permite combinar File Search
        # con Structured Output.
        response_format={
            "type": "text",
            "mime_type":
                "application/json",
            "schema": RAG_SCHEMA,
        },
    )

    print("\nINTERACTION COMPLETA:")
    print(interaction.model_dump_json(indent=2))

    # Documentación:
    # https://docs.python.org/3/library/json.html
    #
    # interaction.output_text es JSON porque
    # response_format lo obligó a respetar el schema.
    rag_result = json.loads(
        interaction.output_text
    )


    # Además del JSON del modelo obtenemos
    # las citations generadas por File Search.
    citations = extractFileCitations(
        interaction
    )


    return rag_result, citations



# Documentación:
# https://ai.google.dev/gemini-api/docs/file-search#citations
#
# File Search puede devolver file_citation dentro
# de las annotations del model_output.
#
# Esto nos permite inspeccionar qué documento y página
# respaldaron realmente la respuesta.
def extractFileCitations(interaction):

    citations = []

    for step in interaction.steps:

        if step.type != "model_output":
            continue

        for content in step.content:

            if (
                content.type != "text"
                or not content.annotations
            ):
                continue

            for annotation in content.annotations:

                if annotation.type == "file_citation":

                    citations.append({
                        "file_name":
                            annotation.file_name,

                        "page_number":
                            getattr(
                                annotation,
                                "page_number",
                                None
                            ),

                        "source":
                            annotation.source,
                    })

    return citations
