import re
FIELDS=['invoice_number','invoice_date','seller_name','client_name','net_amount','tax_amount','gross_amount']
def norm(s): return re.sub(r'[^a-z0-9]','',str(s).casefold())
def analyze_invoice(row,tokens):
    lines=[]
    for _,g in tokens.groupby(['block_num','par_num','line_num'],sort=False):
        lines.append((list(g.text.astype(str)),list(g.conf.astype(float))))
    summary=next((i for i in range(len(lines)-1,-1,-1) if 'summary' in norm(' '.join(lines[i][0]))),0)
    result={}; reasons=[]; evidence=[]
    for field in FIELDS:
        target=norm(row.get(field,'')); hits=[]
        if field=='invoice_date' and target: target=norm(str(row[field])[5:7]+'/'+row[field][8:10]+'/'+row[field][:4])
        if target:
            for words,scores in lines[summary if field.endswith('_amount') else 0:]:
                for i in range(len(words)):
                    for j in range(i+1,min(len(words),i+12)+1):
                        if norm(' '.join(words[i:j]))==target: hits.append((min(scores[i:j]),' '.join(words)))
        chosen=(hits[-1] if field=='gross_amount' else max(hits,default=(None,''),key=lambda x:x[0])) if hits else (None,'')
        result['confidence_'+field]=chosen[0]
        evidence.append(dict(field=field,confidence=chosen[0],line=chosen[1],match_count=len(hits)))
        if chosen[0] is None or chosen[0]<90: reasons.append(field+': '+str(chosen[0]))
    scores=list(result.values()); minimum=min((s for s in scores if s is not None),default=None)
    high=row.get('validation_status')!='auto_approved' or any(s is None or s<70 for s in scores)
    return dict(**result,minimum_confidence=minimum,risk_level='high' if high else 'medium' if minimum<90 else 'low',risk_reasons=reasons),evidence
