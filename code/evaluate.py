import json
import pandas as pd
from config import RAW,PROCESSED
from extraction import normalize_amount
from datetime import datetime
def run():
    a=pd.read_csv(RAW/'annotations.csv',dtype=str,keep_default_na=False); p=pd.read_csv(PROCESSED/'processed_invoices.csv',dtype=str,keep_default_na=False); refs={}; ambiguous=set()
    for r in a.to_dict('records'):
        n=r['File Name']
        if n in refs: ambiguous.add(n)
        try: refs[n]=json.loads(r['Json Data'])
        except (ValueError,TypeError): pass
    rows=[]
    for r in p.to_dict('records'):
        n=r['filename']; ref=refs.get(n)
        if not ref or n in ambiguous: continue
        for f in ['invoice_number','invoice_date','seller_name','client_name']:
            expected=ref.get('invoice',{}).get(f); actual=r[f]
            if not expected: continue
            if f=='invoice_date':
                try: expected=datetime.strptime(expected,'%m/%d/%Y').date().isoformat()
                except ValueError: continue
            rows.append(dict(filename=n,field=f,expected=expected,actual=actual,match=' '.join(str(expected).casefold().split())==' '.join(actual.casefold().split())))
    d=pd.DataFrame(rows,columns=['filename','field','expected','actual','match']); d.to_csv(PROCESSED/'evaluation_details.csv',index=False); d.groupby('field').match.agg(['count','mean']).rename(columns={'mean':'agreement_rate'}).to_csv(PROCESSED/'evaluation_report.csv'); print('Financial annotation agreement excluded: net/gross and tax-rate semantics ambiguous.')
if __name__=='__main__': run()
