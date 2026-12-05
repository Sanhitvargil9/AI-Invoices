import os
import pytesseract
from PIL import Image
from ocr import pytesseract

def extract_ocr_confidence(path):
    with Image.open(path) as im: d=pytesseract.image_to_data(im,lang=os.getenv('OCR_LANGUAGE','eng'),output_type=pytesseract.Output.DATAFRAME)
    return d[d.conf.ge(0)&d.text.notna()].copy()
