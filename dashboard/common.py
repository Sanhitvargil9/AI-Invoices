from pathlib import Path
import pandas as pd
import streamlit as st
import plotly.express as px
ROOT=Path(__file__).resolve().parents[1]
def load():
    p=ROOT/'data/processed'; f=p/'processed_invoices.csv'
    if not f.exists(): st.warning('Run code/run_pipeline.py first'); st.stop()
    d=pd.read_csv(f,dtype={'invoice_number':str}); d['invoice_date']=pd.to_datetime(d.invoice_date,errors='coerce')
    for c in ['net_amount','tax_amount','gross_amount']: d[c]=pd.to_numeric(d[c],errors='coerce')
    if (p/'risk_analysis.csv').exists(): d=d.merge(pd.read_csv(p/'risk_analysis.csv').drop(columns=['validation_status'],errors='ignore'),on='filename',how='left',validate='one_to_one')
    return d
def page(kind):
    st.set_page_config(page_title=kind,layout='wide'); st.title(kind); d=load(); a=d[d.validation_status.eq('auto_approved')].copy(); st.caption('Rule-approved records are not independently verified payments. Amounts assume a common currency.')
    if kind=='Expense Analytics':
        a['month']=a.invoice_date.dt.to_period('M').astype(str); st.plotly_chart(px.line(a.groupby('month',as_index=False).gross_amount.sum(),x='month',y='gross_amount'),use_container_width=True)
    elif kind=='Vendor Analytics': st.plotly_chart(px.bar(a.groupby('seller_name',as_index=False).gross_amount.sum().nlargest(15,'gross_amount'),x='gross_amount',y='seller_name',orientation='h'),use_container_width=True)
    elif kind=='Tax Analytics': st.metric('Total tax',f'{a.tax_amount.sum():,.2f}'); st.plotly_chart(px.histogram(a,x='tax_amount'),use_container_width=True)
    elif kind=='OCR Risk Analytics':
        if 'risk_level' in d: st.plotly_chart(px.histogram(d,x='risk_level',color='validation_status'),use_container_width=True); st.dataframe(d[d.risk_level.eq('high')])
        else: st.info('Run risk analysis first')
    elif kind=='Data Quality': st.plotly_chart(px.histogram(d,x='validation_status'),use_container_width=True); st.dataframe(d[d.validation_status.ne('auto_approved')]); st.dataframe(d.isna().sum().rename('missing'))
    else:
        c=st.columns(4); c[0].metric('Invoices',len(d)); c[1].metric('Rule approved',len(a)); c[2].metric('Gross amount',f'{a.gross_amount.sum():,.2f}'); c[3].metric('Tax',f'{a.tax_amount.sum():,.2f}')
    st.dataframe(a if kind in ['Expense Analytics','Vendor Analytics','Tax Analytics'] else d); st.download_button('Download records',d.to_csv(index=False),'invoices.csv')
