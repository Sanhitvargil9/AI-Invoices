import argparse, os, time
import pandas as pd
import pytesseract
from PIL import Image
from config import IMAGES, OCR, INTERIM
if os.getenv('TESSERACT_CMD'): pytesseract.pytesseract.tesseract_cmd = os.environ['TESSERACT_CMD']
def images(limit=None):
    return sorted(p for p in IMAGES.iterdir() if p.suffix.lower() in {'.jpg','.jpeg','.png','.tif','.tiff'})[:limit]
def run(limit=None, overwrite=False):
    files=images(limit)
    if not files: raise RuntimeError('No images in data/raw/images')
    rows=[]
    for p in files:
        out=OCR/(p.name+'.txt'); start=time.perf_counter(); error=''
        try:
            if overwrite or not out.exists():
                with Image.open(p) as im: text=pytesseract.image_to_string(im,lang=os.getenv('OCR_LANGUAGE','eng'))
                out.write_text(text,encoding='utf-8'); status='success'
            else: text=out.read_text(encoding='utf-8'); status='skipped_existing'
        except Exception as e: text=''; status='failed'; error=str(e)
        rows.append(dict(filename=p.name,status=status,word_count=len(text.split()),character_count=len(text),processing_seconds=time.perf_counter()-start,error=error)); print(p.name,status)
    pd.DataFrame(rows).to_csv(INTERIM/'ocr_processing_log.csv',index=False)
    return rows
if __name__=='__main__':
    a=argparse.ArgumentParser(); a.add_argument('--limit',type=int); a.add_argument('--overwrite',action='store_true'); x=a.parse_args(); run(x.limit,x.overwrite)
