"""Summaries of the selected completed responses only."""
from collections import Counter
from statistics import median
from io import BytesIO

def findings(d):
    if not d['n']:return []
    lines=[f"Accuracy averaged {d['a']:.1f}% for original signs and {d['b']:.1f}% for improved signs. The difference was {d['b']-d['a']:+.1f} percentage points. The selection includes {d['n']} completed responses.",
           f"Ratings of 4 or 5 accounted for {d['ca']:.1f}% of original and {d['cb']:.1f}% of improved sign ratings. Earlier original-sign prompts did not specify clarity."]
    for k,test in d['tests'].items():
        p=test['p']
        if p is None:
            lines.append(k+' · A paired t-test requires at least two participants and variation in paired differences.')
            continue
        prob='< 0.001' if p<.001 else f'= {p:.4g}'
        check=('Inspect the paired differences. The normality check is unavailable.' if test['ad_p'] is None else
               'Normality is questionable. Review the Q-Q plot and signed-rank result.' if test['ad_p']<.05 else
               'Check independence and the Q-Q plot before interpreting.')
        decision='below' if p<.05 else 'at or above'
        lines.append(f"{k} · Mean change {test['mean_difference']:+.2f}, 95% CI [{test['ci_low']:.2f}, {test['ci_high']:.2f}]. Paired t-test p {prob}, {decision} the nominal 0.05 threshold. {check}")
    low=min(x['b'] for x in d['signs'])
    ids=[f"S{x['id']:02d}" for x in d['signs'] if x['b']==low]
    lines.append('All improved signs have equal accuracy. Review the sign table for clarity and timing.' if len(ids)==30 else
        f"Review {', '.join(ids[:5])}"+(f" and {len(ids)-5} others" if len(ids)>5 else '')+f" first. These improved signs had the lowest accuracy ({low:.1f}%). Check their symbols and answer key before changing the designs.")
    return lines

def flags(d):
    def signature(r):return tuple(sorted(r['answers'].items()))
    counts=Counter(signature(r) for r in d['rows'])
    out=[]
    for r in d['rows']:
        reasons=[]
        if counts[signature(r)]>1: reasons.append('Matching responses')
        if len({r['answers'][f'q{i}'] for i in range(6,125,2)})==1:reasons.append('Identical clarity ratings')
        seconds=[v for k,v in r['pageTimes'].items() if 2<=int(k)<62]
        if len(seconds)>=10 and median(seconds)<2:reasons.append('Fast responses')
        out.append({'Respondent':r['id'],'Sign pages timed':len(seconds),'Median seconds':median(seconds) if seconds else None,'Review':', '.join(reasons) or 'No flags'})
    return out

def workbook(d):
    import pandas as pd
    buf=BytesIO()
    with pd.ExcelWriter(buf,engine='openpyxl') as out:
        for name,records in [('Summary',[{'Stage':d['mode'],'Completed':d['n'],'Accuracy (%)':d['accuracy']}]),
                             ('Signs',d['signs']),('Statistics',d['descriptive']),('Quality',flags(d)),
                             ('Coded answers',[{'ID':r['id'],**r['answers']} for r in d['rows']])]:
            pd.DataFrame(records).to_excel(out,sheet_name=name,index=False)
            sheet=out.sheets[name]
            sheet.freeze_panes='B2'
            for column in sheet.columns:
                sheet.column_dimensions[column[0].column_letter].width=min(48,max(10,max(len(str(c.value)) for c in column)+2))
                for c in column:
                    if c.data_type=='f':c.data_type='s'
    return buf.getvalue()
