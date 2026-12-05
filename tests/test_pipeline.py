import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'code'))
from extraction import extract_invoice
from validation_engine import validate_invoice
from risk_engine import analyze_invoice
import pandas as pd
TEXT='Invoice no: 51109338\nDate of issue: 04/13/2013\nSeller: Andrews Ltd\nClient: Becker Ltd\nSUMMARY\nSubtotal: $5 640,17\nTax: $564,02\nTotal: $6 204,19'
def test_extraction():
    r=extract_invoice(TEXT); assert str(r['gross_amount'])=='6204.19'; assert r['extraction_status']=='complete'
def test_validation():
    r=extract_invoice(TEXT); assert validate_invoice(r)['checks_passed']; r['gross_amount']='0'; assert not validate_invoice(r)['checks_passed']
def test_duplicate(): assert not validate_invoice(extract_invoice(TEXT),True)['checks_passed']
def test_risk_missing():
    r=extract_invoice(TEXT); r['validation_status']='auto_approved'; assert analyze_invoice(r,pd.DataFrame(columns=['block_num','par_num','line_num','text','conf']))[0]['risk_level']=='high'
