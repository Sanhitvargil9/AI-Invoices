import argparse
import pandas as pd
from config import ROOT,RAW,PROCESSED,OCR
import ocr,process_invoices,validation_engine,batch_risk_analysis,evaluate

def main():
    p=argparse.ArgumentParser(); p.add_argument('--limit',type=int); p.add_argument('--skip-ocr',action='store_true'); p.add_argument('--postgres',action='store_true'); p.add_argument('--overwrite',action='store_true'); a=p.parse_args()
    if a.limit is not None and a.limit<1: p.error('limit must be positive')
    if a.skip_ocr: process_invoices.run(a.limit)
    else: process_invoices.run(filenames=[r['filename'] for r in ocr.run(a.limit,a.overwrite)])
    df=validation_engine.run(); batch_risk_analysis.run()
    if (RAW/'annotations.csv').exists(): evaluate.run()
    if a.postgres:
        import load_to_postgres; load_to_postgres.run()
    approved=df[df.validation_status.eq('auto_approved')].copy(); approved['gross_amount']=pd.to_numeric(approved.gross_amount); approved['week']=pd.to_datetime(approved.invoice_date).dt.to_period('W').astype(str)
    out=ROOT/'outputs/weekly_summary'; out.mkdir(parents=True,exist_ok=True); approved.groupby('week').gross_amount.agg(['count','sum']).to_csv(out/'weekly_summary.csv'); print('Pipeline complete')
if __name__=='__main__': main()
