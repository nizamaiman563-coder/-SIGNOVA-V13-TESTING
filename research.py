"""Research views. Inputs are authenticated, validated survey results."""
from io import BytesIO
from datetime import datetime, timezone, timedelta
from collections import Counter
import base64
import re
import statistics
import threading
from analysis_engine import PAGES, SIGNS
from insights import findings, flags
from visuals import charts, plot, PURPLE, TEAL

MYT=timezone(timedelta(hours=8))
render_lock=threading.Lock()

def day(row):
    t=row.get('submitted')
    if type(t) is int and 0<t<253402214400:
        return datetime.fromtimestamp(t,MYT).date().isoformat()

def trend(rows):
    counts=Counter((day(r),r['mode']) for r in rows)
    dates=sorted({k[0] for k in counts if k[0]})
    return [{'Date (MYT)':dt,**{m:counts[dt,m] for m in ('Pilot','Actual')}} for dt in dates],sum(v for (k,m),v in counts.items() if not k)

def picture(index,variant):
    page=PAGES[2+30*variant+index]
    if page['sign']!=SIGNS[index]['id']:raise ValueError('Unmatched sign pair')
    return base64.b64decode(page['img'].split(',',1)[1])

def compare_rows(d,i):
    s=d['signs'][i]
    pairs=[]
    for row in d['rows']:
        t=[row['times'].get(f'q{base+2*i}',{}).get('first') for base in (5,65)]
        if None not in t:pairs.append(t)
    a,b=([statistics.mean(col) for col in zip(*pairs)] if pairs else [None,None])
    return [('Accuracy',s['a'],s['b']),('Clarity (4 or 5)',s['ca'],s['cb']),
            ('Incorrect',100-s['a'],100-s['b']),('First answer (s)',a,b)],len(pairs)

def comparison(d):
    import streamlit as st
    i=st.selectbox('Select a sign',list(range(30)),format_func=lambda j:f"S{j+1:02d}  ·  {SIGNS[j]['name']}")
    for j,col in enumerate(st.columns(2)):
        with col:
            with st.container(border=True):
                st.markdown('#### '+['A  ·  Original','B  ·  Improved'][j])
                st.image(picture(i,j),width=245)
                if d['n']:st.metric('Correct answers',f"{d['signs'][i]['ab'[j]]:.1f}%")
    if not d['n']:return
    metrics,n=compare_rows(d,i)
    rows=[]
    for j,(title,a,b) in enumerate(metrics):
        def display(v):
            if v is None:return '—'
            return f'{v:.2f} s' if j==3 else f'{v:.1f}%'
        change='—' if a is None else (f'{b-a:+.2f} s' if j==3 else f'{b-a:+.1f} pp')
        rows.append({'Measure':title,'Original':display(a),'Improved':display(b),'Change':change})
    st.dataframe(rows,hide_index=True,width='stretch')
    st.caption(f'{n} paired timings. Server measurements include network and page delays. pp = percentage points.')
    plot({'pair':('Sign comparison',[r[0] for r in metrics[:3]],[(name,[r[j] for r in metrics[:3]]) for j,name in enumerate(('Original','Improved'),1)],'%',100)},'pair')
    m=d['mcnemar'][i]
    st.write(f"{m['gain']} changed from incorrect to correct and {m['loss']} from correct to incorrect. Holm-adjusted McNemar p = {m['adjusted']:.4g}.")
    with st.expander('Inspect the draft scoring key'):
        for j in (0,1):
            t=PAGES[2+30*j+i]['items'][0]
            st.write(f"Q{t['q']} · "+t['options'][SIGNS[i]['key']])

def png(spec,caption):
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    import textwrap
    title,labels,series,unit,limit=spec
    with render_lock:
        fig=Figure(figsize=(10,max(4,2.2+.47*len(labels))),facecolor='white')
        FigureCanvasAgg(fig)
        ax=fig.add_subplot()
        fig.subplots_adjust(left=.265,right=.90,bottom=.65/fig.get_figheight(),top=1-1.2/fig.get_figheight())
        fig.text(.045,1-.35/fig.get_figheight(),title+'  ('+unit+')',size=16,weight='bold',color='#292343')
        fig.text(.045,1-.64/fig.get_figheight(),caption,size=9,color='#544875')
        for j,(name,values) in enumerate(series):
            y=[i+(j-(len(series)-1)/2)*.38 for i in range(len(labels))]
            bars=ax.barh(y,[v if v is not None else 0 for v in values],height=.32 if len(series)>1 else .5,label=name,color=[PURPLE,TEAL][j])
            precision=0 if unit in ('signs','people') else 3 if unit=='alpha' else 1
            ax.bar_label(bars,labels=['—' if v is None else f'{v:.{precision}f}'+('%' if unit=='%' else '') for v in values],padding=4,fontsize=9)
        ax.set_yticks(range(len(labels)),[textwrap.fill(t,25) for t in labels],fontsize=9)
        ax.set_ylim(len(labels)-.5,-.5)
        if limit and unit!='alpha':ax.set_xlim(0,limit)
        ax.spines[:].set_visible(False)
        ax.grid(axis='x',color='#ede9f6')
        ax.set_axisbelow(True)
        ax.tick_params(length=0,pad=7)
        fig.legend(loc='upper left',bbox_to_anchor=(.035,1-.72/fig.get_figheight()),ncol=2,frameon=False)
        buf=BytesIO()
        fig.savefig(buf,format='png',dpi=300,bbox_inches='tight',pad_inches=.25)
        return buf.getvalue()

def sections(d):
    if not d['n']:return []
    msgs=findings(d)
    tests=[]
    for key,t in d['tests'].items():
        if t['dz'] is not None:tests.append(f"{key} · Cohen's dz = {t['dz']:.3f}.")
    p=d['proportion']
    return [('4.1  Study sample',[f"The {d['mode']} stage included {d['n']} completed questionnaires. Each participant evaluated 30 original and 30 improved signs. The two stages were analysed separately."]),
            ('4.2  Comprehension and clarity',msgs[:2]),
            ('4.3  Paired comparisons',msgs[2:4]+tests),
            ('4.4  Design preference and review',[f"{p['improved']} of {d['n']} participants preferred the improved design ({p['share']:.1f}%). The denominator includes participants without a preference.",msgs[-1]]),
            ('4.5  Interpretation',['The original signs appeared first. Practice, order and fatigue may affect observed differences. Response times include communication delays. Confirm the provisional key and statistical assumptions before thesis submission.'])]

def word(d,scope):
    from docx import Document
    from docx.shared import Inches,Pt,RGBColor
    doc=Document()
    doc.styles['Normal'].font.name='Arial'
    doc.styles['Normal'].font.size=Pt(11)
    doc.styles['Heading 1'].font.color.rgb=RGBColor.from_string('6646A2')
    doc.sections[0].header.paragraphs[0].text='SIGNOVA     /     '+d['mode'].upper()+' STUDY     /     RESEARCH DRAFT'
    doc.add_heading('Chapter 4   Findings',0)
    doc.add_paragraph(scope)
    for i,(heading,body) in enumerate(sections(d)):
        if i in (2,3):doc.add_page_break()
        doc.add_heading(heading,1)
        for paragraph in body:doc.add_paragraph(paragraph)
        if i in (1,2,3):
            key={1:'ratings',2:'erg',3:'q126'}[i]
            doc.add_picture(BytesIO(png(charts(d)[key],f"{d['mode']}   /   N = {d['n']}")),width=Inches(6))
            doc.add_paragraph(f"Figure 4.{i}   {charts(d)[key][0]}",style='Caption')
    doc.add_page_break()
    doc.add_heading('4.6  Results by sign',1)
    doc.add_paragraph('A = original, B = improved. Values show percentages. Clarity counts ratings of 4 or 5.')
    tbl=doc.add_table(rows=0,cols=5)
    tbl.style='Light Shading Accent 1'
    for data in [['Sign','Correct A','Correct B','Clear A','Clear B']]+[[f"S{s['id']:02d}"]+[f"{s[k]:.1f}" for k in ('a','b','ca','cb')] for s in d['signs']]:
        for cell,v in zip(tbl.add_row().cells,data):cell.text=v
    buf=BytesIO()
    doc.save(buf)
    return buf.getvalue()

def qr_bytes(url):
    import qrcode
    if not re.fullmatch(r'https://[A-Za-z0-9-]+[.]streamlit[.]app/?',url):
        raise ValueError('Enter the public Streamlit home URL without a query or sign-in token.')
    buf=BytesIO()
    qrcode.make(url,box_size=12,border=4).save(buf,format='PNG')
    return buf.getvalue()

def invite():
    import streamlit as st
    url=st.text_input('Public survey homepage',value='https://signova-v13.streamlit.app').strip()
    try:code=qr_bytes(url)
    except ValueError as e:st.warning(str(e));return
    a,b=st.columns([1,2])
    a.image(code,width=280)
    b.markdown('### Scan to participate / Imbas untuk menyertai')
    b.write('Open the respondent portal. No account is required. / Buka portal responden. Akaun tidak diperlukan.')
    b.link_button('Check the destination',url)
    b.caption('Confirm the deployed version and test access on a phone before distributing this code.')
    b.download_button('Download QR code',code,'SIGNOVA_Survey.png','image/png')

def exports(d,scope):
    import streamlit as st
    if not d['n']:return
    data=charts(d)
    key=st.selectbox('Individual graph',list(data),format_func=lambda k:data[k][0])
    plot(data,key)
    if st.button('Prepare PNG · 300 dpi'):
        b=png(data[key],f"SIGNOVA   /   {d['mode']}   /   N = {d['n']}   /   "+scope[:85])
        st.download_button('Download PNG',b,f"SIGNOVA_{d['mode']}_{key}.png",'image/png',on_click='ignore')
    st.divider()
    st.subheader('Chapter 4 · Findings')
    for h,body in sections(d):
        st.markdown('#### '+h)
        for p in body:st.write(p)
    if st.button('Prepare editable Word chapter'):
        st.download_button('Download Word chapter',word(d,scope),f"SIGNOVA_{d['mode']}_Chapter_4.docx",'application/vnd.openxmlformats-officedocument.wordprocessingml.document',on_click='ignore')
    st.caption('The PDF Report Studio includes Chapter 4 findings for the selected stage.')

def present(d):
    import streamlit as st
    if not d['n']:return
    pages=['Overview','Clarity','Signs','Ergonomics','Preference','Conclusion']
    slide=st.radio('Presentation · use F11 for full screen',pages,horizontal=True)
    st.markdown(f"## {slide}   ·   {d['mode']} study")
    st.caption(f"{d['n']} completed responses  /  draft scoring key")
    if slide=='Overview':
        for c,name,k in zip(st.columns(3),['Overall accuracy','Original','Improved'],['accuracy','a','b']):
            c.metric(name,f'{d[k]:.1f}%')
        st.subheader(findings(d)[0])
    elif slide=='Signs':comparison(d)
    elif slide=='Conclusion':
        for msg in findings(d):st.write(msg)
    else:plot(charts(d),{'Clarity':'ratings','Ergonomics':'erg','Preference':'q126'}[slide])
