#Cómo instalar
1. Descargar carpeta
2. Crear entorno virtual:

##Windows
python -m venv .venv
./venv/Scripts/Activate.ps1

Si powershell bloquea el script:
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned

##MacOS / Linux
python3 -m venv .venv
source .venv/bin/activate

Para instalar las dependencias:

pip install -r requirements.txt 


