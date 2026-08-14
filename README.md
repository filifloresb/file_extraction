# Atención a Requerimientos de Autoridades

## Instalación

### 1. Crear un entorno virtual

Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Si PowerShell bloquea la activación del entorno:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

macOS o Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Instalar las dependencias

```bash
pip install -r requirements.txt
```

### 3. Configurar la API de Gemini

Crear un archivo `.env` en la raíz del proyecto con la siguiente variable:

```env
GEMINI_API_KEY=tu_api_key
```

Opcionalmente, se pueden mostrar en la terminal las citations devueltas por File Search:

```env
CITATIONS=true
```

Para omitirlas, no agregue la variable o utilice:

```env
CITATIONS=false
```

## Ejecución

Desde la raíz del proyecto ejecutar:

```bash
python main.py
```

En macOS o Linux también puede ejecutarse con:

```bash
python3 main.py
```

## Resultados

El programa muestra los resultados en la terminal y genera los siguientes archivos:

- `resultados/output.json`: resultado de la extracción del oficio (Parte A).
- `resultados/output_rag.json`: resultado de la consulta documental RAG (Parte B).

La primera ejecución crea e indexa automáticamente el File Search Store. Las ejecuciones posteriores reutilizan el identificador guardado en `.env`.
