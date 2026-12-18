from pathlib import Path
import json, math, warnings
import numpy as np
from scipy import stats
from statsmodels.stats.diagnostic import normal_ad
from statsmodels.stats.multitest import multipletests
from collections import Counter
BASE=Path(__file__).parent
SIGNS=json.loads((BASE/'key.json').read_text(encoding='utf-8'))
PAGES=json.loads((BASE/'web/questionnaire.json').read_text(encoding='utf-8'))
ITEMS={f'q{t["q"]}'+(f'_{j}' if t['kind']=='grid' else ''):(list(range(1,6)) if t['kind']=='grid' else t['options']) for p in PAGES for t in p['items'] for j in range(len(t['rows']) if t['kind']=='grid' else 1)}

def clean(rows):
    if not isinstance(rows,list):raise ValueError('Expected an array of V11 sessions.')
    result={}
    for r in rows:
        if not isinstance(r,dict) or r.get('version')!=11 or r.get('mode') not in ('Pilot','Actual') or r.get('complete') is not True:raise ValueError('Only completed V11 sessions are accepted; V10 data is incompatible.')
        if not isinstance(r.get('id'),str) or not r['id'] or len(r['id'])>128:raise ValueError('Missing respondent ID')
        if r['id'].upper().startswith(('DEMO-','TEST-','SAMPLE-')) or any(r.get(k) is True for k in ('demo','test','is_demo','synthetic','sample')):continue
        a=r.get('answers',{}); needed={k:v for k,v in ITEMS.items() if r['mode']=='Pilot' or not k.startswith('q127_')}
        if set(a)!=set(needed) or any(str(a[k]) not in [str(i) for i in range(len(v))] for k,v in needed.items()) or str(a.get('q1'))!='0':raise ValueError('Incomplete or invalid response set.')
        # Keep only recognized data fields, not arbitrary submitted payloads.
        def valid_time(v):return type(v) in (int,float) and math.isfinite(v) and v>=0
        t=r.get('times',{});t=t if isinstance(t,dict) else {}
        times={k:{f:v[f] for f in ('first','last','changes') if f in v and valid_time(v[f])} for k,v in t.items() if k in needed and isinstance(v,dict)}
        pt=r.get('pageTimes',{});pt=pt if isinstance(pt,dict) else {};pt={k:v for k,v in pt.items() if k in {str(i) for i in range(64 if r['mode']=='Pilot' else 63)} and valid_time(v)}
        result[(r['id'],r['mode'])]={'id':r['id'],'mode':r['mode'],'version':11,'complete':True,'answers':{k:str(a[k]) for k in needed},'times':times,'pageTimes':pt,'submitted':r.get('submitted') if type(r.get('submitted')) is int else None}
    return list(result.values())
def val(r,k):return int(r['answers'][k])
def avg(x):return float(np.mean(x)) if len(x) else None
def alpha(x):
    x=np.asarray(x,float)
    if x.ndim!=2 or len(x)<2 or x.shape[1]<2:return None
    v=x.sum(axis=1).var(ddof=1)
    return float(x.shape[1]/(x.shape[1]-1)*(1-x.var(axis=0,ddof=1).sum()/v)) if v>0 else None
def paired(a,b):
    d=np.asarray(b)-np.asarray(a);n=len(d);res={'n':n,'mean_difference':avg(d),'t':None,'p':None,'ci_low':None,'ci_high':None,'dz':None,'ad_stat':None,'ad_p':None,'wilcoxon_w':None,'wilcoxon_p':None,'qq':[]}
    if n>=2 and np.std(d,ddof=1)>0:
        v=stats.ttest_rel(b,a);se=stats.sem(d);q=stats.t.ppf(.975,n-1);res.update(t=float(v.statistic),p=float(v.pvalue),ci_low=float(d.mean()-q*se),ci_high=float(d.mean()+q*se),dz=float(d.mean()/d.std(ddof=1)))
    if n>=8 and np.ptp(d)>0:
        v,p=normal_ad(d);res.update(ad_stat=float(v),ad_p=float(p))
    if n>=2 and not np.any(d!=0):res.update(wilcoxon_w=0.0,wilcoxon_p=1.0)
    if n>=2 and np.any(d!=0):
        with warnings.catch_warnings():
            warnings.simplefilter('ignore');v=stats.wilcoxon(d);res.update(wilcoxon_w=float(v.statistic),wilcoxon_p=float(v.pvalue))
    if n>=3:
        theoretical,ordered=stats.probplot(d,fit=False);res['qq']=[[float(x),float(y)] for x,y in zip(theoretical,ordered)]
    return res

def analyze(rows,mode='Actual',selected='all'):
    rows=clean(rows);cohort=[r for r in rows if selected=='all' or r['id']==selected];rs=[r for r in cohort if r['mode']==mode];n=len(rs)
    acc=[];clar=[];times=[]; sign=[]
    for f,base in enumerate([5,65]):
        acc.append(np.array([[int(val(r,f'q{base+2*j}')==s['key']) for j,s in enumerate(SIGNS)] for r in rs]).reshape(n,30));clar.append(np.array([[val(r,f'q{base+2*j+1}')+1 for j in range(30)] for r in rs]).reshape(n,30));times.append([[r.get('times',{}).get(f'q{base+2*j}',{}).get('first') for r in rs] for j in range(30)])
    for j,s in enumerate(SIGNS):
        a,b=[avg(x[:,j]*100) for x in acc];ca,cb=[avg((x[:,j]>=4)*100) for x in clar];t=[avg([v for v in x[j] if isinstance(v,(int,float)) and math.isfinite(v) and v>=0]) for x in times];sign.append({'id':s['id'],'name':s['name'],'category':s['category'],'a':a,'b':b,'ca':ca,'cb':cb,'timeA':t[0],'timeB':t[1],'priority':None if a is None else 'High' if a<50 else 'Review' if a<75 else 'Monitor'})
    pa,pb=[avg(x.flatten()*100) for x in acc];ca,cb=[avg((x.flatten()>=4)*100) for x in clar];best=max([v for x in sign for v in (x['a'],x['b']) if v is not None],default=None);ties=[f"S{x['id']:02d} {f}" for x in sign for f,k in [('A','a'),('B','b')] if best is not None and x[k]==best]
    factors=['Compatibility','Standardization','Simplicity'];erg=[{'name':k,'a':avg([val(r,f'q125_{i*2}')+1 for r in rs]),'b':avg([val(r,f'q125_{i*2+1}')+1 for r in rs])} for i,k in enumerate(factors)]
    distribution={k:[{'name':v,'count':sum(val(r,k)==i for r in rs)} for i,v in enumerate(ITEMS[k])] for k in ['q2','q3','q4','q126']}
    feedback=[{'name':name,'mean':avg([val(r,f'q127_{i}')+1 for r in rs])} for i,name in enumerate(['Questions easy to understand','Images clear','Length reasonable'])] if mode=='Pilot' else []
    aa,bb=acc[0].mean(axis=1)*100,acc[1].mean(axis=1)*100; ac,bc=clar[0].mean(axis=1),clar[1].mean(axis=1)
    vals=np.column_stack([bb,bc,*[[val(r,f'q125_{i*2+1}')+1 for r in rs] for i in range(3)]]) if n else np.empty((0,5));labels=['Improved accuracy','Improved clarity',*factors];corr=[]
    for i in range(5):
        row=[]
        for j in range(5):
            if n>=3 and np.ptp(vals[:,i])>0 and np.ptp(vals[:,j])>0:
                p=stats.pearsonr(vals[:,i],vals[:,j]);s=stats.spearmanr(vals[:,i],vals[:,j]);row.append({'r':float(p.statistic),'p':float(p.pvalue),'rho':float(s.statistic),'sp':float(s.pvalue)})
            else:row.append(None)
        corr.append(row)
    # Descriptive statistics at the respondent level; no pseudoreplication.
    def desc(name,x):
        return {'name':name,'n':len(x),'mean':avg(x),'sd':float(np.std(x,ddof=1)) if len(x)>1 else None}
    descriptive=[desc('Original accuracy (%)',aa),desc('Improved accuracy (%)',bb),desc('Accuracy difference (pp)',bb-aa),desc('Original clarity (1–5)',ac),desc('Improved clarity (1–5)',bc),desc('Clarity difference (1–5)',bc-ac)]
    ergo_tests={}
    for i,factor in enumerate(factors):
        x=np.array([val(r,f'q125_{i*2}')+1 for r in rs]);y=np.array([val(r,f'q125_{i*2+1}')+1 for r in rs]);descriptive.extend([desc(factor+' A',x),desc(factor+' B',y)])
        v=paired(x,y);ergo_tests[factor]={'n':n,'median_difference':float(np.median(y-x)) if n else None,'w':v['wilcoxon_w'],'p':v['wilcoxon_p'],'nonzero':int(np.count_nonzero(y-x))}
    for k,values in distribution.items():
        for v in values:v['percent']=v['count']/n*100 if n else None
    # Exact one-sided binomial test: improved vs all responses, including no preference.
    k=sum(val(r,'q126')==1 for r in rs);prop={'n':n,'improved':k,'p':None,'share':None,'low':None,'high':None}
    if n:
        test=stats.binomtest(k,n,.5,alternative='greater');ci=stats.binomtest(k,n).proportion_ci(.95,method='exact');prop.update(p=float(test.pvalue),share=k/n*100,low=float(ci.low*100),high=float(ci.high*100))
    # Per-sign matched binary responses; Holm adjustment across the 30 signs.
    mc=[]
    for j,s in enumerate(SIGNS):
        gain=int(np.sum((acc[0][:,j]==0)&(acc[1][:,j]==1)));loss=int(np.sum((acc[0][:,j]==1)&(acc[1][:,j]==0)));p=float(stats.binomtest(gain,gain+loss,.5).pvalue) if gain+loss else (1.0 if n else None)
        mc.append({'id':s['id'],'gain':gain,'loss':loss,'p':p,'adjusted':None})
    if n:
        for v,p in zip(mc,multipletests([v['p'] for v in mc],method='holm')[1]):v['adjusted']=float(p)
    if n:
        for v,p in zip(ergo_tests.values(),multipletests([v['p'] if v['p'] is not None else 1 for v in ergo_tests.values()],method='holm')[1]):v['adjusted']=float(p) if v['p'] is not None else None
    else:
        for v in ergo_tests.values():v['adjusted']=None
    # Optional exploratory ANOVA: respondent accuracy gain by age group.
    groups=[(label,[float(bb[i]-aa[i]) for i,r in enumerate(rs) if val(r,'q2')==j]) for j,label in enumerate(ITEMS['q2'])];present=[x for _,x in groups if x];anova={'groups':[desc(label,x) for label,x in groups], 'f':None,'p':None,'levene_p':None}
    if len(present)>=2 and all(len(x)>=2 for x in present) and any(np.var(x)>0 for x in present):
        v=stats.f_oneway(*present);l=stats.levene(*present,center='median');anova.update(f=float(v.statistic),p=float(v.pvalue),levene_p=float(l.pvalue))
    pids={r['id'] for r in cohort if r['mode']=='Pilot'};aids={r['id'] for r in cohort if r['mode']=='Actual'}
    return {'mode':mode,'n':n,'registered':len(pids|aids),'pilot':len(pids),'actual':len(aids),'both':len(pids&aids),'ids':sorted({r['id'] for r in rows}), 'accuracy':avg(np.concatenate([acc[0].flatten(),acc[1].flatten()])*100),'a':pa,'b':pb,'ca':ca,'cb':cb,'best':best,'ties':ties,'signs':sign,'erg':erg,'dist':distribution,'feedback':feedback,'alpha':[alpha(x) for x in clar],'tests':{'Accuracy (percentage points)':paired(aa,bb),'Clarity (1–5 mean)':paired(ac,bc)},'corr':corr,'labels':labels,'descriptive':descriptive,'erg_tests':ergo_tests,'proportion':prop,'mcnemar':mc,'anova':anova,'duration':avg([sum(v for v in r.get('pageTimes',{}).values() if isinstance(v,(int,float)) and math.isfinite(v) and v>=0)/60 for r in rs if r.get('pageTimes')]),'rows':rs}
