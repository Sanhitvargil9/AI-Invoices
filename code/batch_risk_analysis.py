import json
import pandas as pd
from config import IMAGES,PROCESSED
from ocr_confidence import extract_ocr_confidence
from risk_engine import analyze_invoice,FIELDS
def run():
    df=pd.read_csv(PROCESSED/'processed_invoices.csv',dtype=str,keep_default_na=False); rows=[]; evidence=[]
    for r in df.to_dict('records'):
        try: result,ev=analyze_invoice(r,extract_ocr_confidence(IMAGES/r['filename']))
        except Exception as e: result=dict(risk_level='high',minimum_confidence=None,risk_reasons=[str(e)],**{'confidence_'+f:None for f in FIELDS}); ev=[]
        result['risk_reasons']=json.dumps(result['risk_reasons']); rows.append(dict(filename=r['filename'],validation_status=r['validation_status'],**result)); evidence.extend(dict(filename=r['filename'],**x) for x in ev); print(r['filename'],result['risk_level'])
    pd.DataFrame(rows).to_csv(PROCESSED/'risk_analysis.csv',index=False); pd.DataFrame(evidence,columns=['filename','field','confidence','line','match_count']).to_csv(PROCESSED/'risk_evidence.csv',index=False)
if __name__=='__main__': run()
