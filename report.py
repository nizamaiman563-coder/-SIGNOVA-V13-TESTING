from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from io import BytesIO
from analysis_engine import analyze

def report(rows,mode,selected):
    buf=BytesIO();c=canvas.Canvas(buf,pagesize=landscape(A4));W,H=landscape(A4);blue='#7450CC';mint='#159E85';navy='#292343';muted='#665B80';page=0
    def txt(x,y,s,size=11,col=navy,bold=False):
        c.setFillColor(HexColor(col));c.setFont('Helvetica-Bold' if bold else 'Helvetica',size);c.drawString(x,H-y,str(s).replace('–','-').replace('—','-').replace('²','2'))
    def box(x,y,w,h,color='#FFFFFF'):
        c.setFillColor(HexColor(color));c.roundRect(x,H-y-h,w,h,12,fill=1,stroke=0)
    def line(x,y,s,w=750,size=10):
        for i,t in enumerate(simpleSplit(s,'Helvetica',size,w)):txt(x,y+i*(size+4),t,size,muted)
    def fmt(v,d=1):return '-' if v is None else f'{v:.{d}f}'
    def begin(title,sub):
        nonlocal page
        page+=1;c.setFillColor(HexColor('#F4EFFF'));c.rect(0,0,W,H,fill=1,stroke=0);txt(32,30,'SIGNOVA V13  /  LAVENDER MOBILITY',11,blue,True);txt(32,61,title,25,navy,True);txt(32,82,sub,11,muted);txt(32,H-18,'Confidential research export | Draft scoring key; verify before use',9,muted);txt(W-68,H-18,f'{page:02d}',10,blue,True)
    def end():c.showPage()
    def ring(x,y,label,v,col,sub):
        box(x,y,185,180);txt(x+13,y+24,label,11,navy,True);cx=x+92;cy=H-y-92;c.setStrokeColor(HexColor('#E9E0F7'));c.setLineWidth(12);c.circle(cx,cy,43,stroke=1,fill=0)
        if v is not None and v>0:c.setStrokeColor(HexColor(col));c.arc(cx-43,cy-43,cx+43,cy+43,90,-360*max(0,min(100,v))/100)
        c.setFont('Helvetica-Bold',21);c.setFillColor(HexColor(navy));c.drawCentredString(cx,cy-7,fmt(v)+'%' if v is not None else '-');line(x+12,y+155,sub,160,9)
    def bars(x,y,label,a,b,maxv=100):
        txt(x,y,label,12,navy,True)
        for i,(k,v,col) in enumerate([('Original',a,blue),('Improved',b,mint)]):
            yy=y+22+i*26;txt(x,yy,k,10);box(x+75,yy-10,220,12,'#E2EAF5');
            if v is not None:box(x+75,yy-10,220*max(0,min(maxv,v))/maxv,12,col)
            txt(x+305,yy,fmt(v),10)
    def table(headers,data,widths,y=116,step=24):
        widths=[w*min(1,(W-64)/sum(widths)) for w in widths];x=32;box(x,y-18,sum(widths),24,'#E6DBFA');
        for h,w in zip(headers,widths):txt(x+5,y,h,9,navy,True);x+=w
        for i,row in enumerate(data):
            yy=y+step*(i+1);x=32
            if i%2==0:box(x,yy-16,sum(widths),step,'#FFFFFF')
            for v,w in zip(row,widths):
                st=str(v); maxc=int(w/5.0);txt(x+5,yy,st[:maxc-1]+('…' if len(st)>maxc else '') if len(st)>maxc else st,9);x+=w
    models=[analyze(rows,m,selected) for m in (['Pilot','Actual'] if mode=='Both' else [mode])]
    begin('Research journey · completion','Completed records only | stages analysed separately');d=models[0];
    for i,(label,v) in enumerate([('Respondents',d['registered']),('Pilot completed',d['pilot']),('Actual completed',d['actual']),('Both completed',d['both'])]):
        x=32+i*195;box(x,110,185,93);txt(x+12,136,label,12,muted);txt(x+12,178,v,32,blue,True)
    table(['Stage','N','Accuracy %','Original %','Improved %','Clarity A %','Clarity B %'],[[m['mode'],m['n'],fmt(m['accuracy']),fmt(m['a']),fmt(m['b']),fmt(m['ca']),fmt(m['cb'])] for m in models],[105,60,120,120,120,120,120],245,32)
    line(32,395,'Accuracy is correct MCQ / all answered MCQ. Clarity is the share of 4 or 5 ratings. The latest questionnaires contain no familiarity measure. Pilot and Actual are not pooled; repeated exposure may introduce practice and fatigue effects.');end()
    for d in models:
        sub=f"{d['mode']} dataset | N = {d['n']} completed | {'All respondents' if selected=='all' else 'Individual respondent'}"
        begin('Performance overview',sub)
        for i,(label,v,col,desc) in enumerate([('Overall accuracy',d['accuracy'],blue,'All 60 comprehension items'),('Highest item accuracy',d['best'],'#EA9A23',f"{len(d['ties'])} item(s) tied"),('Original clarity',d['ca'],'#5B8CF8','Ratings 4 or 5'),('Improved clarity',d['cb'],mint,'Ratings 4 or 5')]):ring(32+i*195,105,label,v,col,desc)
        bars(40,330,'Comprehension (%)',d['a'],d['b']);bars(440,330,'Favourable clarity (%)',d['ca'],d['cb']);line(40,435,'Highest item(s): '+(', '.join(d['ties']) or 'No completed data'),745);end()
        for j in (0,15):
            begin(f'Signage performance · {j+1:02d}-{j+15:02d}',sub);table(['Sign','Draft meaning','Acc A %','Acc B %','Clarity A %','Clarity B %','First A s','First B s','Priority'],[[s['id'],s['name'],fmt(s['a']),fmt(s['b']),fmt(s['ca']),fmt(s['cb']),fmt(s['timeA']),fmt(s['timeB']),s['priority'] or '-'] for s in d['signs'][j:j+15]],[40,235,65,65,75,75,65,65,78],118,25);line(32,523,'Priority is a provisional screening heuristic based on original accuracy: <50 high; 50-<75 review; otherwise monitor. Not a regulatory standard.');end()
        begin('Respondent profile & preference',sub)
        for k,(name,values) in enumerate(d['dist'].items()):
            x=32+(k%2)*390;y=110+(k//2)*210;box(x,y,375,195);txt(x+12,y+22,{'q2':'Age group','q3':'Education','q4':'Driving experience','q126':'Preferred design'}[name],12,navy,True)
            for i,v in enumerate(values):txt(x+12,y+44+i*20,v['name'].split(' / ')[0][:37],10);txt(x+272,y+44+i*20,f"{v['count']}  ({fmt(v['percent'])}%)",10,blue,True)
        end()
        begin('Ergonomics & reliability',sub)
        for i,v in enumerate(d['erg']):bars(40,120+i*87,v['name']+' (mean / 5)',v['a'],v['b'],5)
        box(440,105,370,270);txt(455,130,'Cronbach alpha · clarity items',13,navy,True);txt(455,163,'Original: '+fmt(d['alpha'][0],3),15,blue,True);txt(455,192,'Improved: '+fmt(d['alpha'][1],3),15,mint,True);line(455,223,'30 items per format; alpha is not evidence of unidimensionality. Undefined for insufficient sample or constant total scores.',335)
        for i,v in enumerate(d['feedback']):txt(455,285+i*23,v['name']+' : '+fmt(v['mean'],2)+'/5',10)
        line(40,425,'Global compatibility, standardization and simplicity each have one rating per format; separate construct reliability cannot be estimated.');end()
        begin('Statistical intelligence · paired tests',sub);table(['Outcome','N','Mean diff.','t','p','95% CI low','CI high','Cohen dz'],[[k,v['n'],fmt(v['mean_difference'],3),fmt(v['t'],3),fmt(v['p'],5),fmt(v['ci_low'],3),fmt(v['ci_high'],3),fmt(v['dz'],3)] for k,v in d['tests'].items()],[200,48,90,85,85,90,90,90],118,32)
        table(['Outcome','AD A-squared','AD p','Wilcoxon W','Wilcoxon p'],[[k,fmt(v['ad_stat'],4),fmt(v['ad_p'],5),fmt(v['wilcoxon_w'],3),fmt(v['wilcoxon_p'],5)] for k,v in d['tests'].items()],[250,120,120,140,140],260,32);line(32,390,'Paired tests use respondent-level differences (improved minus original). Anderson-Darling checks differences, not raw scores (N >= 8); assess the Q-Q plot and study design. Wilcoxon is a sensitivity analysis, not an automatic replacement. Two-sided tests; p<0.05 is a nominal threshold.');end()
        begin('Descriptive statistics & design comparisons',sub)
        table(['Respondent-level measure','N','Mean','Sample SD'],[[v['name'],v['n'],fmt(v['mean'],3),fmt(v['sd'],3)] for v in d['descriptive']],[330,100,150,150],115,21)
        table(['Wilcoxon factor','N','Nonzero pairs','Median diff.','W','Exact/approx p','Holm p'],[[k,v['n'],v['nonzero'],fmt(v['median_difference'],2),fmt(v['w'],3),fmt(v['p'],5),fmt(v['adjusted'],5)] for k,v in d['erg_tests'].items()],[170,65,100,100,85,110,100],410,24)
        line(32,522,'Signed-rank tests compare paired ordinal design ratings; symmetry is required for a location-shift interpretation. Holm adjusts the three tests.');end()
        begin('Preference inference & McNemar tests',sub);p=d['proportion']
        line(32,112,f"Exact one-sided 1-proportion test: improved preference {p['improved']} / {p['n']} ({fmt(p['share'])}%). p = {fmt(p['p'],5)}; 95% two-sided CI {fmt(p['low'])} to {fmt(p['high'])}%. H0: p <= 0.5. No preference included in denominator.",760,11)
        for side,chunk in enumerate([d['mcnemar'][:15],d['mcnemar'][15:]]):
            x=32+side*395;y=185;box(x,y-18,378,24,'#E6DBFA')
            for off,h in zip([8,68,130,207,295],['Sign','Gain','Loss','Exact p','Holm p']):txt(x+off,y,h,9,navy,True)
            for i,v in enumerate(chunk):
                yy=y+21*(i+1)
                if i%2==0:box(x,yy-14,378,20)
                for off,value in zip([8,68,130,207,295],[v['id'],v['gain'],v['loss'],fmt(v['p'],5),fmt(v['adjusted'],5)]):txt(x+off,yy,value,9)
        line(32,537,'McNemar: exact two-sided tests, per sign, matched wrong-to-correct vs correct-to-wrong counts; Holm adjustment across 30 signs.');end()
        begin('Optional exploratory analyses',sub)
        table(['Spearman rho','Acc B','Clarity B','Compat.','Standard.','Simple'],[[d['labels'][i],*[fmt(x['rho'],2) if x else '-' for x in row]] for i,row in enumerate(d['corr'])],[225,105,105,105,105,105],115,22)
        v=d['anova'];txt(32,263,'One-way ANOVA: accuracy improvement by age group',13,navy,True);txt(32,284,f"F = {fmt(v['f'],3)}     p = {fmt(v['p'],5)}     Levene p = {fmt(v['levene_p'],5)}",11)
        table(['Age group','N','Mean gain (pp)','SD'],[[g['name'].split(' / ')[0],g['n'],fmt(g['mean'],2),fmt(g['sd'],2)] for g in v['groups']],[330,100,150,150],312,24)
        line(32,494,'Exploratory unadjusted associations, not causal effects. ANOVA requires independent observations, residual normality and comparable group variances. Sparse groups yield unavailable results.');end()
    c.save();return buf.getvalue()
