import json
from datetime import date
from decimal import Decimal, InvalidOperation
import pandas as pd
from config import PROCESSED
def validate_invoice(r,is_duplicate=False):
    errors=[]
    def fail(code,msg): errors.append(dict(rule=code,message=msg))
    for k,c in [('invoice_number','V001'),('seller_name','V003'),('client_name','V004')]:
        if not str(r.get(k) or '').strip(): fail(c,'Missing '+k)
    try:
        d=date.fromisoformat(str(r.get('invoice_date')))
        if d>date.today(): fail('V010','Future date')
    except ValueError: fail('V002','Invalid date')
    vals=[]
    for k,c in [('net_amount','V005'),('tax_amount','V006'),('gross_amount','V007')]:
        try:
            v=Decimal(str(r.get(k))); assert v.is_finite()
            if v<0: fail('V008','Negative '+k)
        except (InvalidOperation,AssertionError): v=None; fail(c,'Invalid '+k)
        vals.append(v)
    diff=None if None in vals else abs(vals[0]+vals[1]-vals[2]); valid=None if diff is None else diff<=Decimal('.02')
    if valid is False: fail('V009','Financial mismatch')
    if is_duplicate: fail('V011','Potential duplicate')
    if r.get('extraction_status')=='failed': fail('V012','Extraction failed')
    return dict(validation_status='manual_review' if errors else 'auto_approved',checks_passed=not errors,arithmetic_valid=valid,reconciliation_difference=diff,validation_error_count=len(errors),validation_errors=errors)
def run():
    df=pd.read_csv(PROCESSED/'extracted_invoices.csv',dtype=str,keep_default_na=False)
    keys=df[['seller_name','invoice_number']].apply(lambda s:s.str.casefold().str.strip()); dup=keys.duplicated(keep=False)&keys.ne('').all(axis=1)
    rows=[]
    for i,r in df.iterrows():
        v=validate_invoice(r.to_dict(),bool(dup[i])); v['validation_errors']=json.dumps(v['validation_errors']); rows.append({**r.to_dict(),**v,'potential_duplicate':bool(dup[i])})
    out=pd.DataFrame(rows); out.to_csv(PROCESSED/'processed_invoices.csv',index=False); print(out.validation_status.value_counts()); return out
if __name__=='__main__': run()
