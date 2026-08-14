#import requests
#import os
from  dotenv import load_dotenv
from pathlib import Path
import logging
#from pypdf import PdfReader
import pdfplumber
from pdfplumber.ctm import CTM
from google import genai

#Cargar variables de entorno
load_dotenv()

#SDK de Google Gen AI
def sendToLLM():
    client = genai.Client()
    interaction = client.interactions.create(
        model="gemini-3.6-flash",
        input="Explain how AI works in a few words"
    )
    print(interaction.output_text)


sendToLLM()


text=""
library=0
#Función para saber si es parte del sello o no
def extractStamp(pdf):
    document_text =""
    stamp_text=""
    for page in pdf.pages:
        #La clase page tiene propiedad chars que en este caso definí como character para mayor legibilidad. 
        # Consultar documentación para las propiedades del objeto .chars https://pypi.org/project/pdfplumber/#user-content-objects 
        for character in page.chars:
            rotation = round(CTM(*character["matrix"]).skew_x,1)
            if rotation == 1.5:
                document_text += character["text"]
            if rotation == 16.5:
                stamp_text += character["text"]
    text = document_text + "\nSELLO:\n" + stamp_text
    print(text)
    return text



def sendToLLM():
    return "hola"

          
#Programa principal
try:
    with pdfplumber.open("Oficio_no_8847.pdf") as pdf:
           claudeText = extractStamp(pdf)

except Exception:
    logging.exception("Error al abrir pdf")




