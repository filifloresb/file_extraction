# pdf_utils.py

import pdfplumber
from pdfplumber.ctm import CTM


# Documentación:
# https://github.com/jsvine/pdfplumber
#
# Extracción específica del oficio de prueba.
# Separa cuerpo y sello según la rotación observada en sus caracteres.
def extract_stamp(pdf):
    document_text = ""
    stamp_text = ""

    for page in pdf.pages:

        for character in page.chars:

            rotation = round(
                CTM(*character["matrix"]).skew_x,
                1
            )

            if rotation == 1.5:
                document_text += character["text"]

            if rotation == 16.5:
                stamp_text += character["text"]

    return document_text + "\nSELLO:\n" + stamp_text