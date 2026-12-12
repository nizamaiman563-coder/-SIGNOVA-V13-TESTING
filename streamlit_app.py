"""SIGNOVA V13: single-link, server-side Streamlit research application."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
import base64, csv, io, json, time, re, html, sys
from urllib.parse import urlsplit
from diagnostics import classify, safe_log
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from analysis_engine import PAGES, ITEMS, analyze
from storage import DB, MODES, valid_hash, valid_code, digest
from report import report

st.set_page_config(page_title='SIGNOVA V13.1 | Lavender Mobility',page_icon='🚘',layout='wide',initial_sidebar_state='collapsed')
st.markdown('''<style>
.stApp{background:radial-gradient(ellipse at 90% 5%,#fce3f5 0,transparent 45%),radial-gradient(ellipse at 12% 10%,#dfd4ff 0,transparent 55%),#f4efff;color:#292343}
.block-container{max-width:1320px;padding-top:2rem;padding-bottom:3rem}
[data-testid="stVerticalBlockBorderWrapper"],[data-testid="stMetric"]{background:rgba(255,255,255,.78);border:1px solid #fff;border-radius:22px;box-shadow:0 10px 36px #7450cc14;padding:1rem;backdrop-filter:blur(14px)}
[data-testid="stSidebar"]{background:#eee5ff} .stButton button,.stDownloadButton button{border-radius:12px;font-weight:650;min-height:44px}
.hero{padding:28px 32px;border-radius:26px;background:linear-gradient(125deg,#ffffffd9,#e6d9ffb0,#fce2f5a0);border:1px solid white;box-shadow:0 16px 45px #7450cc1c;margin-bottom:20px}
.hero h1{font-size:clamp(30px,5vw,53px);letter-spacing:-1px;margin:.25em 0;color:#292343}.tag{font-size:12px;font-weight:800;letter-spacing:.15em;color:#7450cc}.sub{color:#665b80}.route{height:8px;background:linear-gradient(90deg,#7450cc,#a78bfa,#159e85);border-radius:10px;margin:20px 0}
/* Explicit contrast for browsers that prefer dark mode or lack config.toml. */
.stApp, [data-testid="stAppViewContainer"] {color-scheme:light; color:#292343}
[data-testid="stHeader"]{background:#f4efff; color:#292343}
[data-testid="stHeader"] button,[data-testid="stHeader"] svg{color:#292343;fill:currentColor}
[data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] p, [data-testid="stCaptionContainer"], [data-testid="stMarkdownContainer"] p, [data-testid="stRadio"] label, [data-testid="stRadio"] label p, [data-testid="stMetricLabel"], [data-testid="stMetricValue"] {color:#292343 !important}
[data-testid="stForm"]{background:rgba(255,255,255,.82);border:1px solid #d8c9f5;border-radius:20px;padding:1.2rem}
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="select"] > div, [data-testid="stTextInput"] input {background:#fff !important;color:#292343 !important;border-color:#c9b8ec !important}
[data-testid="stTextInput"] input::placeholder{color:#75698b !important}
[data-testid="stTextInput"] button{background:#fff !important;color:#292343 !important}
[data-testid="stTextInput"] svg{fill:currentColor;color:#292343}
.stButton button[kind="primary"], [data-testid="stFormSubmitButton"] button[kind="primary"]{background:#7450cc !important;color:white !important;border-color:#7450cc !important}
.stButton button[kind="primary"] p,[data-testid="stFormSubmitButton"] button[kind="primary"] p{color:white !important}
.stButton button[kind="secondary"],.stDownloadButton button{background:white;color:#292343;border:1px solid #c9b8ec}
[data-testid="stAlert"] [data-testid="stMarkdownContainer"] p{color:inherit !important}
@media(max-width:600px){.block-container{padding:1.2rem}.hero{padding:18px}}
</style>''',unsafe_allow_html=True)
S=st.session_state

def reroute(page):S['screen']=page;st.rerun()
def secret(k):
    try:return str(st.secrets[k]).strip()
    except Exception:return os.getenv(k,'').strip()
URL=secret('DATABASE_URL');admins={u:secret('ADMIN_'+u.upper()+'_HASH') for u in ('Haziqah','Nizam')}
def url_ready(url):
    try:
        p=urlsplit(url)
        return (p.scheme in ('postgresql','postgres') and bool(p.hostname and p.username and p.password)
                and not any(x in url for x in ('YOUR_','YOUR-','PROJECT_REF','ENCODED_PASSWORD','POOLER_HOST','[YOUR'))
                and not any(c.isspace() for c in url))
    except ValueError:return False
if not url_ready(URL) or not all(valid_hash(v) for v in admins.values()):
    print('SIGNOVA CONFIG database_uri_format='+str(url_ready(URL))+' admin_hash_formats='+str(all(valid_hash(v) for v in admins.values())),flush=True)
    st.title('SIGNOVA V13.1 · Configuration required');st.error('The deployment configuration is incomplete or malformed. Ask the administrator to check Streamlit Secrets. The server has no local-storage fallback.');st.stop()
db=DB(URL)
if 'screen' not in S:S['screen']='home'

def error(operation='operation'):
    exc=sys.exc_info()[1]
    if exc is None:
        st.error('Operation failed. Retry or resume from the main page.');return
    code,detail=classify(exc);safe_log(exc,operation)
    if operation=='login':st.error(f'{detail} (Reference: {code})')
    else:st.error(f'Operation not confirmed. Retry or resume from the main page. (Reference: {code})')
def hero(title,sub):
    st.markdown(f'<div class="hero"><div class="tag">SIGNOVA V13.1 · LAVENDER CLOUD INTELLIGENCE</div><h1>{html.escape(title)}</h1><div class="sub">{html.escape(sub)}</div><div class="route"></div></div>',unsafe_allow_html=True)
def home():
    hero('Better signs. Safer journeys.','Traffic sign comprehension through ergonomic design / Kajian kefahaman papan tanda trafik')
    a,b=st.columns(2)
    with a:
        with st.container(border=True):
            st.markdown('### 🚘 Respondent portal');st.write('Start your journey / Mulakan perjalanan. No account required / Tiada akaun diperlukan.');st.caption('Pilot → Actual · English + Bahasa Melayu · 30 sign pairs per stage')
            if st.button('Start or resume survey / Mula atau sambung',type='primary',use_container_width=True):reroute('entry')
    with b:
        with st.container(border=True):
            st.markdown('### 🔐 Researcher portal');st.write('Protected analytics, statistical intelligence and research reporting.');st.caption('Authorized administrators only')
            if st.button('Researcher login',use_container_width=True):reroute('login')
    st.caption('UniKL MITEC · Research platform · Anonymous survey participation')
def back():
    if st.button('← Main page / Halaman utama',key='back_'+S['screen']):reroute('home')
def entry():
    back();hero('Your research journey','No username or password required / Tiada nama pengguna atau kata laluan diperlukan')
    st.info('A private recovery code lets you resume after closing the browser. Keep it somewhere safe. / Kod pemulihan peribadi membolehkan anda menyambung selepas menutup pelayar. Simpan kod dengan selamat.')
    if S.get('code') and st.button('Continue this session / Sambung sesi ini',type='primary'):reroute('survey')
    if st.button('Start new participation / Mula penyertaan baharu',type='primary'):
        try:S['code']=db.new();S['clockkey']=None;S['actual_ready']=False;reroute('recovery')
        except Exception:error()
    with st.form('recover_form'):
        code=st.text_input('Optional recovery code / Kod pemulihan pilihan',type='password')
        go=st.form_submit_button('Resume saved progress / Sambung kemajuan tersimpan')
    if go:
        try:
            c=code.strip();db.journey(c);S['code']=c;S['clockkey']=None;S['actual_ready']=False;reroute('survey')
        except ValueError:st.error('Recovery code not found / Kod pemulihan tidak dijumpai.')
        except Exception:error()
def recovery():
    hero('Save your recovery code','Simpan kod pemulihan anda');st.warning('This is not a login password. It is a private anonymous recovery code. Save it before proceeding; do not share it. / Ini bukan kata laluan log masuk. Simpan kod ini dan jangan kongsikannya.')
    st.code(S['code'],language=None);st.download_button('Save recovery code / Simpan kod',S['code']+'\n',file_name='SIGNOVA_recovery_code.txt',mime='text/plain')
    if st.button('Continue / Teruskan',type='primary'):reroute('survey')
def changed(k,w):
    elapsed=max(0,time.monotonic()-S['page_start']);t=S['observed'].setdefault(k,{'first':elapsed,'changes':0});
    if 'last' in t:t['changes']+=1
    t['last']=elapsed

def image_data(p):
    if p.get('img'):st.image(base64.b64decode(p['img'].split(',',1)[1]),width=340,caption=None)
def widget(t,mode,index):
    st.markdown(f"**Q{t['q']} · {t['en']}**");st.caption(t['bm'])
    found={}
    if t['kind']=='grid':
        for j,label in enumerate(t['rows']):
            k=f'q{t["q"]}_{j}';w=f'w_{digest(S["code"])[:12]}_{mode}_{index}_{k}'
            v=st.radio(label,list(range(5)),index=None,format_func=lambda i:str(i+1),horizontal=True,key=w,on_change=changed,args=(k,w));found[k]=v
    else:
        k=f'q{t["q"]}';w=f'w_{digest(S["code"])[:12]}_{mode}_{index}_{k}'
        v=st.radio('Answer / Jawapan',list(range(len(t['options']))),index=None,format_func=lambda i:str(t['options'][i]),horizontal=t['kind']=='scale',key=w,label_visibility='collapsed',on_change=changed,args=(k,w));found[k]=v
    return found

def survey():
    if not S.get('code'):reroute('entry')
    try:done,d=db.journey(S['code'])
    except Exception:error();back();return
    if d is None:hero('Journey complete / Kajian selesai','Thank you for participating / Terima kasih kerana mengambil bahagian');st.success('Pilot and Actual submissions are saved. / Kedua-dua kajian telah disimpan.');back();return
    mode=d['mode'];index=d['index'];total=MODES[mode]
    if index==total:
        hero('Submit '+mode+' Study','All completed pages are saved / Semua halaman lengkap telah disimpan')
        if st.button('Submit stage / Hantar kajian',type='primary'):
            try:db.finish(S['code'],mode);S['clockkey']=None;reroute('checkpoint' if mode=='Pilot' else 'survey')
            except Exception:error()
        back();return
    if mode=='Actual' and index==0 and not S.get('actual_ready'):reroute('checkpoint')
    p=PAGES[index];clockkey=(S['code'],mode,index)
    if S.get('clockkey')!=clockkey:S['clockkey']=clockkey;S['page_start']=time.monotonic();S['observed']={}
    st.caption(f'SIGNOVA V13  /  {mode.upper()} STUDY · KAJIAN '+('RINTIS' if mode=='Pilot' else 'SEBENAR'))
    st.progress(index/total,text=f'Page / Halaman {index+1} of / daripada {total}');st.subheader(f"Section {p['section']} · {p['title']}")
    vals={}
    with st.container(border=True):
        if p.get('img') and p.get('sign'):
            l,r=st.columns([1,2]);
            with l:image_data(p)
            with r:
                for t in p['items']:vals.update(widget(t,mode,index))
        else:
            for t in p['items']:
                if t.get('img'):image_data(t)
                elif p.get('img') and t['q']==126:image_data(p)
                vals.update(widget(t,mode,index))
    if st.button('Save & continue / Simpan dan teruskan',type='primary',disabled=any(v is None for v in vals.values()),use_container_width=True):
        if index==0 and vals.get('q1')!=0:reroute('ineligible')
        try:
            db.save(S['code'],mode,index,{k:str(v) for k,v in vals.items()},S['observed'],time.monotonic()-S['page_start']);S['clockkey']=None;st.rerun()
        except ValueError as e:st.error(str(e))
        except Exception:error()
    st.caption('Only completed pages are saved. Timing is an approximate server-observed interaction duration, not laboratory reaction time. / Hanya halaman lengkap disimpan.')
    with st.expander('Recovery code / Kod pemulihan'):st.code(S['code'],language=None)
    back()
def checkpoint():
    hero('Pilot checkpoint / Pusat pemeriksaan rintis','Take a break before the Actual Study / Berehat sebelum kajian sebenar')
    st.success('Pilot submitted / Kajian rintis telah dihantar.');st.write('No scores or correct answers are shown between stages. / Tiada skor atau jawapan betul dipaparkan antara peringkat.')
    if st.button('Start Actual Study / Mulakan kajian sebenar',type='primary'):S['actual_ready']=True;reroute('survey')
    back()
def login():
    back();hero('Researcher access','Private analytics workspace')
    with st.form('login_form',clear_on_submit=True):
        u=st.text_input('Username',placeholder='Haziqah or Nizam');p=st.text_input('Password',type='password',placeholder='Enter your private password');go=st.form_submit_button('Sign in',type='primary')
    if go:
        try:
            token,msg=db.login(u.strip(),p,admins)
            if token:S['admin_token']=token;reroute('admin')
            else:st.error(msg)
        except Exception:error('login')

def fmt(v,suffix=''):return '—' if v is None or (isinstance(v,float) and not __import__('math').isfinite(v)) else f'{v:.1f}{suffix}'
def ring(title,v,color,sub):
    n=0 if v is None else max(0,min(100,v));st.markdown(f'''<div style="padding:16px;border-radius:20px;background:#ffffffd9;text-align:center;box-shadow:0 10px 25px #7450cc15"><b>{html.escape(title)}</b><div style="margin:16px auto;width:128px;height:128px;border-radius:50%;background:conic-gradient({color} {n}%,#eae0fa 0);display:grid;place-items:center"><div style="width:100px;height:100px;background:white;border-radius:50%;display:grid;place-items:center;font-size:23px;font-weight:800">{fmt(v,'%')}</div></div><small>{html.escape(sub)}</small></div>''',unsafe_allow_html=True)
def table(rows):st.dataframe(pd.DataFrame(rows),hide_index=True,use_container_width=True)
def compare(d):
    f=go.Figure();f.add_bar(name='Original',x=['Accuracy','Favourable clarity'],y=[d['a'],d['ca']],marker_color='#8865DC');f.add_bar(name='Improved',x=['Accuracy','Favourable clarity'],y=[d['b'],d['cb']],marker_color='#159E85');f.update_layout(barmode='group',yaxis_range=[0,100],yaxis_title='%',paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(255,255,255,.6)',height=340);st.plotly_chart(f,use_container_width=True)
def overview(d,other):
    for col,lab,key in zip(st.columns(4),['Respondents completed','Pilot completed','Actual completed','Both completed'],['registered','pilot','actual','both']):col.metric(lab,d[key])
    for c,m in zip(st.columns(4),[('Overall accuracy',d['accuracy'],'#7450CC','All 60 items'),('Highest item',d['best'],'#e5a22b',f"{len(d['ties'])} tied item(s)"),('Original clarity',d['ca'],'#8865DC','Ratings 4–5'),('Improved clarity',d['cb'],'#159E85','Ratings 4–5')]):
        with c:ring(*m)
    st.markdown('#### Stage comparison');table([{k:m[k] for k in ('mode','n','accuracy','a','b','ca','cb')} for m in sorted([d,other],key=lambda m:m['mode']!='Pilot')]);compare(d)
def download_csv(rows):
    out=io.StringIO();w=csv.writer(out);w.writerow(['id','mode',*ITEMS]);
    for r in rows:w.writerow([r['id'],r['mode'],*[r['answers'].get(k,'') for k in ITEMS]])
    return out.getvalue().encode('utf-8-sig')
def timing_csv(rows):
    out=io.StringIO();w=csv.writer(out);w.writerow(['id','mode','item','answer_index','first_seconds','last_seconds','changes']);
    for r in rows:
        for k,a in r['answers'].items():
            t=r.get('times',{}).get(k,{});w.writerow([r['id'],r['mode'],k,a,t.get('first',''),t.get('last',''),t.get('changes','')])
    return out.getvalue().encode('utf-8-sig')
def admin():
    token=S.get('admin_token','')
    try:user=db.authorized(token)
    except PermissionError:S.pop('admin_token',None);reroute('login')
    except Exception:error();back();return
    with st.sidebar:
        st.markdown('## SIGNOVA V13');st.caption('Research intelligence · '+user)
        nav=st.radio('Workspace',['Executive overview','Respondent monitoring','Pilot study','Actual study','Signage performance','Ergonomic evaluation','Descriptive statistics','Reliability analysis','Hypothesis testing','Proportion & McNemar','Correlation analysis','One-way ANOVA','Redesign recommendations','PDF Report Studio','Data management'])
        if st.button('Logout',type='primary'):
            try:db.logout(token)
            finally:
                S.pop('admin_token',None);S.pop('report_bytes',None);S.pop('report_scope',None);reroute('home')
    hero(nav,'Lavender Mobility · real responses only · confidential researcher workspace')
    try:rows=db.rows(token);counts=db.counts(token)
    except Exception:error();return
    cols=st.columns([1,2,1]);mode=cols[0].selectbox('Research stage',['Actual','Pilot'],index=0);selected=cols[1].selectbox('Respondent',['all']+sorted({r['id'] for r in rows}),format_func=lambda x:'All respondents' if x=='all' else x);cols[2].button('Refresh')
    if nav=='Pilot study':mode='Pilot'
    if nav=='Actual study':mode='Actual'
    d=analyze(rows,mode,selected);other=analyze(rows,'Pilot' if mode=='Actual' else 'Actual',selected)
    st.caption(f'{mode} · N = {d["n"]} completed · no demo data. Draft answer key requires supervisor verification. Pilot and Actual are separate datasets.')
    if not d['n']:st.info('No completed responses in this selection. Unavailable statistics are shown as blank.')
    if nav=='Executive overview':overview(d,other)
    elif nav=='Respondent monitoring':
        st.metric('Anonymous participant identities created (all)',counts['started']);st.metric('Pilot drafts (all)',counts['drafts'].get('Pilot',0));st.metric('Actual drafts (all)',counts['drafts'].get('Actual',0));overview(d,other)
    elif nav in ('Pilot study','Actual study'):
        overview(d,other)
        for k,v in d['dist'].items():st.markdown('#### '+{'q2':'Age group','q3':'Education','q4':'Driving experience','q126':'Preference'}[k]);table(v)
        if d['feedback']:st.markdown('#### Pilot feedback');table(d['feedback'])
    elif nav=='Signage performance':table(d['signs']);st.caption('First selection times are server-observed and include communication delay.')
    elif nav=='Ergonomic evaluation':table(d['erg']);table([{'factor':k,**v} for k,v in d['erg_tests'].items()])
    elif nav=='Descriptive statistics':
        table(d['descriptive']);st.metric('Mean saved page duration (minutes)',fmt(d['duration']));
        for k,v in d['dist'].items():st.markdown('#### '+{'q2':'Age group','q3':'Education','q4':'Driving experience','q126':'Preference'}[k]);table(v)
    elif nav=='Reliability analysis':
        st.metric('Original clarity · Cronbach alpha',fmt(d['alpha'][0]));st.metric('Improved clarity · Cronbach alpha',fmt(d['alpha'][1]));st.caption('30 items per format. Alpha is conditional on measurement suitability; not evidence of unidimensionality.')
    elif nav=='Hypothesis testing':
        st.markdown('#### Anderson–Darling normality and paired t-test');table([{'measure':k,**{a:b for a,b in v.items() if a!='qq'}} for k,v in d['tests'].items()]);st.caption('AD requires at least eight nonconstant paired differences. Two-sided paired t-test; interpret with normality and study assumptions. Wilcoxon results also shown.');
        for k,v in d['tests'].items():
            if v['qq']:
                q=pd.DataFrame(v['qq'],columns=['Theoretical quantile','Observed difference']);st.markdown('#### Q–Q · '+k);st.scatter_chart(q,x='Theoretical quantile',y='Observed difference')
        st.markdown('#### Wilcoxon · paired ergonomic items');table([{'factor':k,**v} for k,v in d['erg_tests'].items()])
    elif nav=='Proportion & McNemar':
        st.markdown('#### Exact one-sided 1-proportion test');table([d['proportion']]);st.caption('Improved design vs all responses, including no preference; H0: proportion = 0.5, H1: > 0.5.');st.markdown('#### Per-sign exact McNemar · Holm correction');table(d['mcnemar'])
    elif nav=='Correlation analysis':
        st.caption('Exploratory Spearman correlation; no causal interpretation.');v=[[c['rho'] if c else None for c in r] for r in d['corr']];f=go.Figure(go.Heatmap(z=v,x=d['labels'],y=d['labels'],zmin=-1,zmax=1,colorscale='RdBu',reversescale=True));st.plotly_chart(f,use_container_width=True);table([{'variable 1':a,'variable 2':b,'rho':d['corr'][i][j]['rho'] if d['corr'][i][j] else None,'p':d['corr'][i][j]['sp'] if d['corr'][i][j] else None} for i,a in enumerate(d['labels']) for j,b in enumerate(d['labels']) if i<j])
    elif nav=='One-way ANOVA':st.caption('Optional exploratory comparison of accuracy gain across age groups. Inspect assumptions and group sizes.');table(d['anova']['groups']);table([{k:v for k,v in d['anova'].items() if k!='groups'}])
    elif nav=='Redesign recommendations':st.caption('Provisional original accuracy thresholds: below 50% high, 50–<75% review, otherwise monitor. Not a regulatory standard.');table(sorted(d['signs'],key=lambda x:x['a'] if x['a'] is not None else 101))
    elif nav=='PDF Report Studio':
        typ=st.selectbox('Report type',['Both','Pilot','Actual']);st.write('A4 landscape · Power BI-inspired report · real completed data only')
        # Generate on this authenticated rerun, not in an unauthenticated separate callback.
        if st.button('Generate PDF',type='primary'):
            try:S['report_bytes']=report(db.rows(token),typ,selected);S['report_scope']=(token,typ,selected)
            except Exception:error()
        if S.get('report_scope')==(token,typ,selected):st.download_button('Download PDF',S['report_bytes'],f'SIGNOVA_V13_{typ}.pdf','application/pdf')
    elif nav=='Data management':
        st.caption('Private exports. Includes completed responses for both stages; drafts are retained in PostgreSQL. Answer indices are zero-based. Keep backups confidential.');st.download_button('Backup completed responses (JSON)',json.dumps(rows,ensure_ascii=False,allow_nan=False),'SIGNOVA_V13_backup.json','application/json');st.download_button('Export coded responses (CSV)',download_csv(rows),'SIGNOVA_V13_responses.csv','text/csv');st.download_button('Export item timings (CSV)',timing_csv(rows),'SIGNOVA_V13_timings.csv','text/csv');st.download_button('Download coding dictionary',json.dumps(ITEMS,ensure_ascii=False,indent=2),'SIGNOVA_V13_codebook.json','application/json')

screen=S['screen']
if screen=='home':home()
elif screen=='entry':entry()
elif screen=='recovery':recovery()
elif screen=='survey':survey()
elif screen=='checkpoint':checkpoint()
elif screen=='ineligible':hero('Participation ended / Penyertaan tamat','Valid licence and voluntary consent required / Lesen sah dan persetujuan diperlukan');S.pop('code',None);back()
elif screen=='login':login()
elif screen=='admin':admin()
else:reroute('home')
