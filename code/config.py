
from pathlib import Path
import os
from dotenv import load_dotenv

# Project root directory
ROOT = Path(__file__).resolve().parents[1]

# Load project environment variables
load_dotenv(ROOT / '.env', override=True)

# Data directories
RAW = ROOT / 'data/raw'
IMAGES = RAW / 'images'
INTERIM = ROOT / 'data/interim'
OCR = INTERIM / 'ocr_results'
PROCESSED = ROOT / 'data/processed'

# Create directories if they do not exist
for p in (IMAGES, OCR, PROCESSED):
    p.mkdir(parents=True, exist_ok=True)
