import os
from pathlib import Path
import time
import json
from dotenv import set_key
from config import RAG_SCHEMA, REFERENCE_DOCS, ENV_FILE, MODEL


RAG_PROMPT_PATH = Path("prompts/rag_prompt.txt")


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
def setupRAG(client):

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
def queryRAG(
    document_text,
    store_name,
    client,
    include_citations=False,
):

    # El prompt se conserva como entregable separado.
    # Así cualquier cambio en el .txt afecta la ejecución real.
    rag_prompt = RAG_PROMPT_PATH.read_text(
        encoding="utf-8"
    )

    rag_prompt = rag_prompt.replace(
        "{{DOCUMENT_TEXT}}",
        document_text,
    )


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

    # Documentación:
    # https://docs.python.org/3/library/json.html
    #
    # interaction.output_text es JSON porque
    # response_format lo obligó a respetar el schema.
    rag_result = json.loads(
        interaction.output_text
    )


    citations = []

    # La extracción de citations es opcional porque no forma
    # parte del esquema JSON solicitado para la Parte B.
    if include_citations:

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
