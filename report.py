from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from io import BytesIO
from analysis_engine import analyze
from visuals import charts

from insights import findings
from research import sections, picture, compare_rows
from reportlab.lib.utils import ImageReader

def report(rows,mode,selected,scope=''):
    buf=BytesIO();c=canvas.Canvas(buf,pagesize=landscape(A4));W,H=landscape(A4);blue='#7450CC';mint='#159E85';navy='#292343';muted='#665B80';page=0
    def txt(x,y,s,size=11,col=navy,bold=False):
        c.setFillColor(HexColor(col));c.setFont('Helvetica-Bold' if bold else 'Helvetica',size);c.drawString(x,H-y,str(s).replace('–','-').replace('—','-').replace('²','2'))
    def box(x,y,w,h,color='#FFFFFF'):
        c.setFillColor(HexColor(color));c.roundRect(x,H-y-h,w,h,min(12,w/2,h/2),fill=1,stroke=0)
    def line(x,y,s,w=750,size=10):
        for i,t in enumerate(simpleSplit(s,'Helvetica',size,w)):txt(x,y+i*(size+4),t,size,muted)
    def fmt(v,d=1):return '-' if v is None else f'{v:.{d}f}'
    def begin(title,sub):
        nonlocal page
        page+=1;c.setFillColor(HexColor('#F4EFFF'));c.rect(0,0,W,H,fill=1,stroke=0);txt(32,30,'SIGNOVA V15.1  /  LAVENDER MOBILITY',11,blue,True);txt(32,61,title,25,navy,True);txt(32,82,sub,11,muted);txt(32,H-18,'Confidential research export | Draft scoring key; verify before use',9,muted);txt(W-68,H-18,f'{page:02d}',10,blue,True)
    def end():c.showPage()
    def ring(x,y,label,v,col,sub):
        box(x,y,185,180);txt(x+13,y+24,label,11,navy,True);cx=x+92;cy=H-y-92;c.setStrokeColor(HexColor('#E9E0F7'));c.setLineWidth(12);c.circle(cx,cy,43,stroke=1,fill=0)
        if v is not None and v>0:c.setStrokeColor(HexColor(col));c.arc(cx-43,cy-43,cx+43,cy+43,90,-360*max(0,min(100,v))/100)
        c.setFont('Helvetica-Bold',21);c.setFillColor(HexColor(navy));c.drawCentredString(cx,cy-7,fmt(v)+'%' if v is not None else '-');line(x+12,y+155,sub,160,9)
    def bars(x,y,label,a,b,maxv=100):
        txt(x,y,label,12,navy,True)
        for i,(k,v,col) in enumerate([('Original',a,blue),('Improved',b,mint)]):
            yy=y+22+i*26;txt(x,yy,k,10);box(x+75,yy-10,220,12,'#E2EAF5');
            if v is not None and v>0:c.setFillColor(HexColor(col));c.rect(x+75,H-yy-2,220*min(maxv,v)/maxv,12,fill=1,stroke=0)
            txt(x+305,yy,fmt(v),10)
    def table(headers,data,widths,y=116,step=24):
        widths=[w*min(1,(W-64)/sum(widths)) for w in widths];x=32;box(x,y-18,sum(widths),24,'#E6DBFA');
        for h,w in zip(headers,widths):txt(x+5,y,h,9,navy,True);x+=w
        for i,row in enumerate(data):
            yy=y+step*(i+1);x=32
            if i%2==0:box(x,yy-16,sum(widths),step,'#FFFFFF')
            for v,w in zip(row,widths):
                st=str(v); maxc=int(w/5.0);txt(x+5,yy,st[:maxc-1]+('…' if len(st)>maxc else '') if len(st)>maxc else st,9);x+=w
    def panel(spec,x,y,w,h):
        title,labels,series,unit,limit=spec
        box(x,y,w,h)
        txt(x+12,y+20,title+'  ('+unit+')',11,navy,True)
        for i,(name,_) in enumerate(series):
            xx=x+13+i*140
            box(xx,y+30,8,8,[blue,mint][i])
            txt(xx+13,y+37,name,9,muted)
        values=[v for _,vs in series for v in vs if v is not None]
        lo=min([0]+values)
        hi=limit or max([1]+values)
        left=x+max(c.stringWidth(t,'Helvetica',8) for t in labels)+24
        span=x+w-left-58
        zero=left-lo*span/(hi-lo)
        step=(h-58)/len(labels)
        for i,label in enumerate(labels):
            yy=y+50+(i+.5)*step
            txt(x+12,yy+3,label,8)
            for j,(_,vs) in enumerate(series):
                v=vs[i]
                cy=yy+(j-(len(series)-1)/2)*min(10,step*.43)
                height=min(8,step*.32)
                c.setFillColor(HexColor('#F1EDF9'));c.rect(left,H-cy-height/2,span,height,fill=1,stroke=0)
                col=[blue,mint][j]
                if v is not None:
                    c.setFillColor(HexColor(col));c.rect(zero,H-cy-height/2,v*span/(hi-lo),height,fill=1,stroke=0)
                precision=3 if unit=='alpha' else 0 if unit in ('signs','people') else 1
                txt(left+span+5,cy+2,fmt(v,precision),6 if len(series)>1 and len(labels)>15 else 8,col,True)
        if lo<0:
            c.setLineWidth(.5);c.setStrokeColor(HexColor(muted));c.line(zero,H-y-48,zero,H-y-h+7)
    def graph_pages(d,sub):
        specs=charts(d)
        def pair(title,keys,note):
            if not any(k in specs for k in keys):return
            for start in (0,15):
                begin(title+f'  /  {start+1:02d}-{start+15:02d}',sub)
                for i,key in enumerate(keys):
                    if key in specs:
                        heading,labels,series,unit,limit=specs[key]
                        limit=limit or max([1]+[x for _,values in series for x in values if x is not None])
                        sliced=[(k,v[start:start+15]) for k,v in series]
                        panel((heading,labels[start:start+15],sliced,unit,limit),32+i*394,98,383,435)
                    else:txt(44+i*394,150,'No recorded values',11,muted)
                line(32,552,note,770,9);end()
        pair('Sign comparison',('accuracy','clarity'),'S01 to S30 match the sign tables. Each percentage uses the completed responses for that sign and design.')
        pair('Response time and answer changes',('time','changes'),'Time includes network delay. A change compares correctness for the same person across designs. A dash means unavailable.')
        for title,keys,note in [
          ('Respondent profile and preference',('q2','q3','q4','q126'),'Shares use all completed responses in this selection, including respondents with no design preference.'),
          ('Clarity and design ratings',('ratings','erg','pilot','alpha'),'Each respondent rates 30 signs per design. Reliability requires variation in total scores. Pilot feedback is collected only in the Pilot.'),
          ('Where to review the design',('review','age'),'Priority uses original accuracy. Age comparisons show improved minus original accuracy in percentage points (pp).')]:
            keys=[k for k in keys if k in specs]
            if not keys:continue
            begin(title,sub)
            for i,key in enumerate(keys):
                panel(specs[key],32+(i%2)*394,99+(i//2)*219,383,211 if len(keys)>2 else 418)
            line(32,553,note,770,9);end()
        if any(cell for row in d['corr'] for cell in row):
            begin('Spearman correlation',sub)
            names=['Accuracy','Clarity','Compatibility','Standardization','Simplicity']
            box(32,99,775,423)
            txt(48,128,'Improved signs',12,navy,True)
            for i,name in enumerate(names):
                txt(206+i*118,128,name,10,navy,True);txt(48,177+i*68,name,10)
                for j,cell in enumerate(d['corr'][i]):
                    rho=cell['rho'] if cell else None
                    rgb=(16,127,112) if (rho or 0)>=0 else (116,80,204)
                    color='#'+''.join(f'{round(247+(v-247)*abs(rho or 0)):02x}' for v in rgb)
                    box(201+j*118,143+i*68,112,62,color)
                    txt(238+j*118,178+i*68,fmt(rho,2),12,'#FFFFFF' if abs(rho or 0)>.65 else navy,True)
            line(45,548,'Purple = negative, teal = positive. Darker cells indicate stronger associations. A dash means insufficient data or no variation.');end()
        if any(t['qq'] for t in d['tests'].values()):
            begin('Normal Q-Q plots of paired differences',sub)
            for i,(name,t) in enumerate(d['tests'].items()):
                points=t['qq']
                if not points:continue
                x=32+i*393;box(x,105,382,392);txt(x+15,133,name,12,navy,True)
                xs,ys=zip(*points)
                xmin,xmax,ymin,ymax=min(xs),max(xs),min(ys),max(ys)
                def pos(a,b):
                    return x+56+300*(a-xmin)/(xmax-xmin),H-445+280*((b-ymin)/(ymax-ymin) if ymax>ymin else .5)
                c.setLineWidth(.6);c.setStrokeColor(HexColor(muted));c.line(x+51,H-450,x+361,H-450);c.line(x+51,H-450,x+51,H-160)
                for j in range(5):
                    txt(x+45+75*j,465,fmt(min(xs)+(max(xs)-min(xs))*j/4),8)
                    if max(ys)>min(ys) or j==2:txt(x+12,448-70*j,fmt(min(ys)+(max(ys)-min(ys))*j/4,2),8)
                txt(x+145,487,'Theoretical quantile',9,muted)
                c.setFillColor(HexColor(blue))
                for a,b in points:c.circle(*pos(a,b),2.5,fill=1,stroke=0)
            line(32,530,'Vertical axis shows observed differences (improved minus original). A roughly straight pattern is consistent with normally distributed differences.');end()
    models=[analyze(rows,m,selected) for m in (['Pilot','Actual'] if mode=='Both' else [mode])]
    begin('Traffic sign comprehension','Ergonomic design study   /   '+mode+'   /   '+('All respondents' if selected=='all' else 'Individual respondent'))
    box(32,110,777,375)
    txt(55,155,'Study objective',16,blue,True)
    line(55,184,'Compare correct interpretation and perceived clarity of 30 original and 30 improved traffic signs.',680,12)
    txt(55,240,'Method',16,blue,True)
    line(55,269,'Each participant completes the Pilot before the Actual study. The report compares paired outcomes within each stage. Repeated exposure and order effects can influence results.',680,12)
    txt(55,343,'Selection',16,blue,True)
    line(55,372,scope or 'All demographic groups',680,11)
    line(55,465,'Use the provisional key only after confirming the correct answers. No incomplete records enter the analysis.',690,10)
    end()
    begin('Research journey · completion','Completed records only | stages analysed separately');d=models[0];
    for i,(label,v) in enumerate([('Respondents',d['registered']),('Pilot completed',d['pilot']),('Actual completed',d['actual']),('Both completed',d['both'])]):
        x=32+i*195;box(x,110,185,93);txt(x+12,136,label,12,muted);txt(x+12,178,v,32,blue,True)
    table(['Stage','N','Accuracy %','Original %','Improved %','Clarity A %','Clarity B %'],[[m['mode'],m['n'],fmt(m['accuracy']),fmt(m['a']),fmt(m['b']),fmt(m['ca']),fmt(m['cb'])] for m in models],[105,60,120,120,120,120,120],245,32)
    for i,(label,k) in enumerate([('Pilot completed','pilot'),('Actual completed','actual'),('Both completed','both')]):
        yy=335+i*19
        txt(32,yy,label,9)
        box(150,yy-9,550,10,'#E6DBFA')
        if d[k]:box(150,yy-9,550*d[k]/d['registered'],10,blue if i==0 else mint)
        txt(709,yy,d[k],9,navy,True)
    line(32,405,'Accuracy is correct MCQ / all answered MCQ. Clarity is the share of 4 or 5 ratings. The latest questionnaires contain no familiarity measure. Pilot and Actual are not pooled; repeated exposure may introduce practice and fatigue effects.');line(32,451,'Clarity / Kejelasan: 1 = Very unclear / Sangat tidak jelas, 5 = Very clear / Sangat jelas. Earlier original signs used a general rating prompt. Check collection periods before comparing ratings across versions.');end()
    for d in models:
        sub=f"{d['mode']} dataset | N = {d['n']} completed | {'All respondents' if selected=='all' else 'Individual respondent'}"
        if not d['n']:
            begin('No completed responses',sub);line(32,134,'No charts or test results are available for this selection.');end();continue
        begin('Performance overview',sub)
        for i,(label,v,col,desc) in enumerate([('Overall accuracy',d['accuracy'],blue,'All 60 comprehension items'),('Highest item accuracy',d['best'],'#EA9A23',f"{len(d['ties'])} item(s) tied"),('Original clarity',d['ca'],'#5B8CF8','Ratings 4 or 5'),('Improved clarity',d['cb'],mint,'Ratings 4 or 5')]):ring(32+i*195,105,label,v,col,desc)
        bars(40,330,'Comprehension (%)',d['a'],d['b']);bars(440,330,'Favourable clarity (%)',d['ca'],d['cb']);line(40,435,'Highest item(s): '+(', '.join(d['ties']) or 'No completed data'),745);end()
        begin('Chapter 4 · Findings and interpretation',sub)
        for j,message in enumerate(findings(d)):
            y=105+j*82
            box(32,y,776,74)
            txt(44,y+30,str(j+1).zfill(2),14,blue,True)
            line(85,y+25,message,690,11)
        end()
        begin('Chapter 4 · Design preference and effect sizes',sub)
        iy=120
        for h,paras in sections(d)[2:]:
            txt(32,iy,h,14,blue,True)
            iy+=22
            for para in paras:
                line(32,iy,para,750,10)
                iy+=15*len(simpleSplit(para,'Helvetica',10,750))+9
            iy+=14
        end()
        begin('Ranked sign comparison',sub)
        ranked=sorted(d['signs'],key=lambda v:-v['b'])
        for side in range(2):
            x=32+side*395
            for j,h in enumerate(['Sign','A correct','B correct','A clear','B clear']):
                txt(x+[5,69,146,224,303][j],118,h,10,navy,True)
            for i,row in enumerate(ranked[side*15:side*15+15]):
                y=128+26*i
                txt(x+6,y+15,f"S{row['id']:02d}",10,navy,True)
                for j,key in enumerate(('a','b','ca','cb')):
                    v=row[key]
                    color='#'+''.join(f'{round(a+(b-a)*v/100):02x}' for a,b in zip((243,238,255),(85,51,168)))
                    box(x+56+78*j,y,75,23,color)
                    txt(x+77+78*j,y+15,fmt(v)+'%',9,'#FFFFFF' if v>=57 else navy,True)
        line(32,542,'Ranked by improved accuracy. A = original, B = improved. Clear = rating 4 or 5. Darker cells indicate higher percentages.')
        end()
        for start in range(0,30,3):
            begin(f'Original and improved signs  /  {start+1:02d}-{start+3:02d}',sub)
            for offset in range(3):
                i=start+offset
                s=d['signs'][i]
                y=100+offset*150
                box(32,y,776,141)
                txt(46,y+19,f"S{i+1:02d}   {s['name']}",11,navy,True)
                for j,label in enumerate(('A   Original','B   Improved')):
                    x=46+109*j
                    c.drawImage(ImageReader(BytesIO(picture(i,j))),x,H-y-114,94,85,preserveAspectRatio=True)
                    txt(x+13,y+130,label,9,blue if j==0 else mint,True)
                metrics,n=compare_rows(d,i)
                for x,h in zip([298,463,564,670],['Measure','Original','Improved','Change']):
                    txt(x,y+34,h,9,muted,True)
                for a,(label,v,w) in enumerate(metrics):
                    yy=y+53+18*a
                    txt(298,yy,label,10)
                    if v is None:
                        txt(463,yy,'Unavailable',9,muted)
                        continue
                    for x,val,color in [(463,v,blue),(564,w,mint)]:
                        txt(x,yy,f'{val:.2f} s' if a==3 else f'{val:.1f}%',10,color,True)
                    txt(670,yy,f'{w-v:+.2f} s' if a==3 else f'{w-v:+.1f} pp',10,navy,True)
                txt(298,y+129,f'{n} paired timing records. Change = improved minus original.',9,muted)
            line(32,557,'pp = percentage points. Times include network delay. Clarity is the share of ratings of 4 or 5.',760,9)
            end()
        graph_pages(d,sub)
        for j in (0,15):
            begin(f'Signage performance · {j+1:02d}-{j+15:02d}',sub);table(['Sign','Draft meaning','Acc A %','Acc B %','Clarity A %','Clarity B %','First A s','First B s','Priority'],[[s['id'],s['name'],fmt(s['a']),fmt(s['b']),fmt(s['ca']),fmt(s['cb']),fmt(s['timeA']),fmt(s['timeB']),s['priority'] or '-'] for s in d['signs'][j:j+15]],[40,235,65,65,75,75,65,65,78],118,25);line(32,523,'Priority is a provisional screening heuristic based on original accuracy: <50 high; 50-<75 review; otherwise monitor. Not a regulatory standard.');end()
        begin('Profile and preference counts',sub)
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
