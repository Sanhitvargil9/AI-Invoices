import os
import pandas as pd
import psycopg2
from psycopg2.extras import Json,execute_values
from config import ROOT,PROCESSED
def run():
    url=os.getenv('DATABASE_URL'); assert url,'Set DATABASE_URL in .env'
    with psycopg2.connect(url) as conn:
        with conn.cursor() as c:
            for n in ('01_create_staging.sql','02_create_warehouse.sql'): c.execute((ROOT/'code/sql'/n).read_text())
            for table,file in [('invoices','processed_invoices.csv'),('risk','risk_analysis.csv')]:
                df=pd.read_csv(PROCESSED/file,dtype=str,keep_default_na=False); c.execute('DELETE FROM staging.'+table); execute_values(c,'INSERT INTO staging.'+table+' (filename,payload) VALUES %s',[(r['filename'],Json(r)) for r in df.to_dict('records')])
            for n in ('03_load_warehouse.sql','04_kpi_queries.sql','05_validation_checks.sql'): c.execute((ROOT/'code/sql'/n).read_text())
            c.execute('SELECT * FROM warehouse.validation_checks'); checks=c.fetchall(); print(checks)
            if any(n for _,n in checks): raise RuntimeError('Warehouse validation failed; transaction rolled back')
if __name__=='__main__': run()
