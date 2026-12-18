"""SIGNOVA V15.1: single-link, server-side Streamlit research application."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
import base64, csv, io, json, time, re, html, sys
from urllib.parse import urlsplit
from diagnostics import classify, safe_log
import streamlit as st
import research
import glass_ui
import pandas as pd
import plotly.graph_objects as go
from analysis_engine import PAGES, ITEMS, analyze
from storage import DB, MODES, valid_hash, valid_code, digest
from report import report
from insights import findings, flags, workbook
from visuals import SCALE, charts, plot

st.set_page_config(page_title='SIGNOVA V15.1 | Lavender Mobility',page_icon='🚘',layout='wide',initial_sidebar_state='collapsed')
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
URL=secret('DATABASE_URL');admins={u:secret('ADMIN_'+u.upper()+'_HASH') for u in ('Haziqah',)}
def url_ready(url):
    try:
        p=urlsplit(url)
        return (p.scheme in ('postgresql','postgres') and bool(p.hostname and p.username and p.password)
                and not any(x in url for x in ('YOUR_','YOUR-','PROJECT_REF','ENCODED_PASSWORD','POOLER_HOST','[YOUR'))
                and not any(c.isspace() for c in url))
    except ValueError:return False
if not url_ready(URL) or not all(valid_hash(v) for v in admins.values()):
    print('SIGNOVA CONFIG database_uri_format='+str(url_ready(URL))+' admin_hash_formats='+str(all(valid_hash(v) for v in admins.values())),flush=True)
    st.title('SIGNOVA V15.1 · Configuration required');st.error('The deployment configuration is incomplete or malformed. Ask the administrator to check Streamlit Secrets. The server has no local-storage fallback.');st.stop()
db=DB(URL,[x.strip() for x in secret('EXCLUDE_IDS').split(',') if x.strip()])
if 'screen' not in S:S['screen']='home'

def error(operation='operation'):
    exc=sys.exc_info()[1]
    if exc is None:
        st.error('Operation failed. Retry or resume from the main page.');return
    code,detail=classify(exc);safe_log(exc,operation)
    if operation=='login':st.error(f'{detail} (Reference: {code})')
    else:st.error(f'Operation not confirmed. Retry or resume from the main page. (Reference: {code})')
def hero(title,sub):
    st.markdown(f'<div class="hero"><div class="tag">SIGNOVA V15.1 · UniKL MITEC</div><h1>{html.escape(title)}</h1><div class="sub">{html.escape(sub)}</div><div class="route"></div></div>',unsafe_allow_html=True)
def home():
    st.html(glass_ui.intro(S.get('motion',True)))
    a,b=st.columns(2,gap='medium')
    with a:
        with st.container(key='participant'):
            st.html(glass_ui.portal('survey','Respondent portal','Portal responden','Take the survey without an account.','Jawab soal selidik tanpa akaun.'))
            if st.button('Start or resume / Mula atau sambung',type='primary',width='stretch'):reroute('entry')
    with b:
        with st.container(key='research'):
            st.html(glass_ui.portal('lock','Researcher portal','Portal penyelidik','Sign in to view responses and reports.','Log masuk untuk melihat respons dan laporan.'))
            if st.button('Researcher login / Log masuk',width='stretch'):reroute('login')
    left,right=st.columns([3,1])
    left.html('<div class="sv-foot"><b>UniKL MITEC</b> &nbsp; · &nbsp; Pilot → Actual &nbsp; · &nbsp; English + Bahasa Melayu</div>')
    right.toggle('Motion / Animasi',value=S.get('motion',True),key='motion_control',on_change=motion_choice)

def motion_choice():
    S['motion']=S['motion_control']
def back():
    if st.button('← Main page / Halaman utama',key='back_'+S['screen']):S.pop('position',None);S['clockkey']=None;reroute('home')
def entry():
    back();hero('Your research journey','No username or password required / Tiada nama pengguna atau kata laluan diperlukan')
    st.info('A private recovery code lets you resume after closing the browser. Keep it somewhere safe. / Kod pemulihan peribadi membolehkan anda menyambung selepas menutup pelayar. Simpan kod dengan selamat.')
    if S.get('code') and st.button('Continue this session / Sambung sesi ini',type='primary'):reroute('survey')
    if st.button('Start new participation / Mula penyertaan baharu',type='primary'):
        try:S['code']=db.new();S['position']=('Pilot',0);S.pop('pending_record',None);S['clockkey']=None;S['actual_ready']=False;reroute('recovery')
        except Exception:error()
    with st.form('recover_form'):
        code=st.text_input('Optional recovery code / Kod pemulihan pilihan',type='password')
        go=st.form_submit_button('Resume saved progress / Sambung kemajuan tersimpan')
    if go:
        try:
            c=code.strip();_,saved=db.journey(c);S['pending_record']=saved;S['position']=(saved['mode'],saved['index']) if saved else None;S['code']=c;S['clockkey']=None;S['actual_ready']=False;reroute('survey')
        except ValueError:st.error('Recovery code not found / Kod pemulihan tidak dijumpai.')
        except Exception:error()
def recovery():
    hero('Save your recovery code','Simpan kod pemulihan anda');st.warning('This is not a login password. It is a private anonymous recovery code. Save it before proceeding; do not share it. / Ini bukan kata laluan log masuk. Simpan kod ini dan jangan kongsikannya.')
    st.code(S['code'],language=None);st.download_button('Save recovery code / Simpan kod',S['code']+'\n',file_name='SIGNOVA_recovery_code.txt',mime='text/plain')
    if st.button('Continue / Teruskan',type='primary'):reroute('survey')
def changed(k,w):
    elapsed=max(0,time.monotonic()-S['page_start']);t=S['observed'].setdefault(k,{'first':elapsed,'changes':0});
    if 'last' in t:t['changes']+=1
    t['last']=max(t.get('last',0),elapsed)
    mode,index=S['position']
    if index and S.get('autosave'):
        try:
            db.partial(S['code'],mode,index,k,S[w],t)
            S['partial_ok']=True
        except Exception:S['partial_ok']=False

@st.cache_resource
def decoded_images():
    return {obj['img']:base64.b64decode(obj['img'].split(',',1)[1])
            for p in PAGES for obj in [p,*p['items']] if obj.get('img')}
@st.dialog('Sign / Papan tanda',width='large')
def zoom(p):
    st.image(decoded_images()[p['img']],width='stretch')
def image_data(p):
    if p.get('img'):st.image(decoded_images()[p['img']],width=340,caption=None)
def widget(t,mode,index):
    lang=S.get('language','English + BM')
    heading=t['bm'] if lang=='Bahasa Melayu' else t['en']
    st.markdown(f"**Q{t['q']} · {heading}**")
    if lang=='English + BM':st.markdown(t['bm'])
    found={}
    if t['kind']=='grid':
        for j,label in enumerate(t['rows']):
            k=f'q{t["q"]}_{j}';w=f'w_{digest(S["code"])[:12]}_{mode}_{index}_{k}'
            v=st.radio(label,list(range(5)),index=None,format_func=lambda i:str(i+1),horizontal=True,key=w,on_change=changed,args=(k,w));found[k]=v
    else:
        k=f'q{t["q"]}';w=f'w_{digest(S["code"])[:12]}_{mode}_{index}_{k}'
        v=st.radio('Answer / Jawapan',list(range(len(t['options']))),index=None,format_func=lambda i:f'{i+1} · {SCALE[i]}' if t['kind']=='scale' else str(t['options'][i]),horizontal=False,key=w,label_visibility='collapsed',on_change=changed,args=(k,w));found[k]=v
    return found

def survey():
    if not S.get('code'):reroute('entry')
    try:
        if 'position' not in S:
            _,saved=db.journey(S['code']);S['pending_record']=saved
            S['position']=(saved['mode'],saved['index']) if saved else None
        d=S['position']
    except Exception:error();back();return
    if d is None:hero('Journey complete / Kajian selesai','Thank you for participating / Terima kasih kerana mengambil bahagian');st.success('Pilot and Actual submissions are saved. / Kedua-dua kajian telah disimpan.');back();return
    mode,index=d;total=MODES[mode]
    if index==total:
        hero('Submit '+mode+' Study','All completed pages are saved / Semua halaman lengkap telah disimpan')
        if st.button('Submit stage / Hantar kajian',type='primary'):
            try:db.finish(S['code'],mode);S.pop('position',None);S['clockkey']=None;reroute('checkpoint' if mode=='Pilot' else 'survey')
            except Exception:error()
        back();return
    if mode=='Actual' and index==0 and not S.get('actual_ready'):reroute('checkpoint')
    p=PAGES[index];clockkey=(S['code'],mode,index)
    if S.get('clockkey')!=clockkey:
        S['clockkey']=clockkey
        S['page_start']=time.monotonic()
        record=S.pop('pending_record',None) or {}
        S['observed']=record.get('pending_times',{})
        S.pop('partial_ok',None)
        for key,value in record.get('pending',{}).items():
            S[f'w_{digest(S["code"])[:12]}_{mode}_{index}_{key}']=value
    if index:
        st.toggle('Auto-save selections / Simpan pilihan secara automatik',value=False,key='autosave',
                  help='Saves each selection after consent. This can add network delay. / Setiap pilihan disimpan selepas persetujuan. Sambungan mungkin lebih perlahan.')
        if S.get('partial_ok') is False:st.warning('Auto-save failed. Use Save & continue. / Gagal disimpan. Tekan Simpan dan teruskan.')
    st.caption(f'SIGNOVA V15.1  /  {mode.upper()} STUDY · KAJIAN '+('RINTIS' if mode=='Pilot' else 'SEBENAR'))
    durations=S.get('pace',{}).get(clockkey[:2],[])
    eta=f' · ~{max(1,round(sum(durations)/len(durations)*(total-index)/60))} min' if len(durations)>=3 else ''
    st.progress(index/total,text=f'{index/total:.0%} · Page / Halaman {index+1} of / daripada {total} · {total-index} left / baki{eta}');st.subheader(f"Section {p['section']} · {p['title']}")
    st.selectbox('Question language / Bahasa soalan',['English + BM','English','Bahasa Melayu'],key='language')
    vals={}
    with st.container(key='assessment'):
        if p.get('img') and p.get('sign'):
            l,r=st.columns([1,2]);
            with l:
                if st.button('Enlarge / Besarkan',key='zoom'+str(index)):zoom(p)
                image_data(p)
            with r:
                for t in p['items']:vals.update(widget(t,mode,index))
        else:
            for t in p['items']:
                if t.get('img'):image_data(t)
                elif p.get('img') and t['q']==126:image_data(p)
                vals.update(widget(t,mode,index))
    if st.button('Save & continue / Simpan dan teruskan',type='primary',disabled=any(v is None for v in vals.values()),width='stretch'):
        if index==0 and vals.get('q1')!=0:reroute('ineligible')
        try:
            result=db.save(S['code'],mode,index,{k:str(v) for k,v in vals.items()},S['observed'],time.monotonic()-S['page_start'])
            if result=='saved':
                S['position']=(mode,index+1)
                S.setdefault('pace',{}).setdefault(clockkey[:2],[]).append(time.monotonic()-S['page_start'])
            else:S.pop('position',None)
            S['clockkey']=None
            st.rerun()
        except ValueError as e:S.pop('position',None);st.error(str(e))
        except Exception:error()
    st.caption('Save & continue confirms this page. Timing includes network delay. / Simpan dan teruskan mengesahkan halaman ini. Masa termasuk kelewatan rangkaian.')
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
        u=st.text_input('Username',placeholder='Researcher username');p=st.text_input('Password',type='password',placeholder='Enter your private password');go=st.form_submit_button('Sign in',type='primary')
    if go:
        try:
            token,msg=db.login(u.strip(),p,admins)
            if token:S['admin_token']=token;reroute('admin')
            else:st.error(msg)
        except Exception:error('login')

def fmt(v,suffix=''):return '—' if v is None or (isinstance(v,float) and not __import__('math').isfinite(v)) else f'{v:.1f}{suffix}'
def ring(title,v,color,sub):
    n=0 if v is None else max(0,min(100,v));st.markdown(f'''<div style="padding:16px;border-radius:20px;background:#ffffffd9;text-align:center;box-shadow:0 10px 25px #7450cc15"><b>{html.escape(title)}</b><div style="margin:16px auto;width:128px;height:128px;border-radius:50%;background:conic-gradient({color} {n}%,#eae0fa 0);display:grid;place-items:center"><div style="width:100px;height:100px;background:white;border-radius:50%;display:grid;place-items:center;font-size:23px;font-weight:800">{fmt(v,'%')}</div></div><small>{html.escape(sub)}</small></div>''',unsafe_allow_html=True)
def table(rows):st.dataframe(pd.DataFrame(rows),hide_index=True,width='stretch')
def compare(d):
    if not d['n']:return
    f=go.Figure();f.add_bar(name='Original',x=['Accuracy','Favourable clarity'],y=[d['a'],d['ca']],marker_color='#8865DC');f.add_bar(name='Improved',x=['Accuracy','Favourable clarity'],y=[d['b'],d['cb']],marker_color='#159E85');f.update_traces(texttemplate='%{y:.1f}%',textposition='outside',cliponaxis=False);f.update_layout(barmode='group',yaxis_range=[0,115],yaxis_title='%',paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(255,255,255,.6)',height=340);st.plotly_chart(f,width='stretch')
def overview(d,other):
    for col,lab,key in zip(st.columns(4),['Respondents completed','Pilot completed','Actual completed','Both completed'],['registered','pilot','actual','both']):col.metric(lab,d[key])
    for c,m in zip(st.columns(4),[('Overall accuracy',d['accuracy'],'#7450CC','All 60 items'),('Highest item',d['best'],'#e5a22b',f"{len(d['ties'])} tied item(s)"),('Original clarity',d['ca'],'#8865DC','Ratings 4–5'),('Improved clarity',d['cb'],'#159E85','Ratings 4–5')]):
        with c:ring(*m)
    plot({'progress':('Completed stages',['Pilot','Actual','Both'],[('Respondents',[d['pilot'],d['actual'],d['both']])],'people',None)},'progress')
    st.caption('Highest accuracy · '+(', '.join(d['ties']) or 'No scores')+' · A = original, B = improved')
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
@st.fragment(run_every=10)
def monitor(token,target):
    try:
        live=db.live(token)
    except PermissionError:
        S['screen']='login'
        st.rerun()
    except Exception:
        error()
        return
    st.caption('Live completions · all participants · updated every 10 seconds')
    plot({'live':('Completed submissions',['Pilot','Actual'],[('Completed',[live.get(k,0) for k in ('Pilot','Actual')])],'people',None)},'live')
    if target:st.progress(min(1.,live.get('Actual',0)/target),text=f"Actual study · {live.get('Actual',0)} of {target} target")
def admin():
    token=S.get('admin_token','')
    try:user=db.authorized(token)
    except PermissionError:S.pop('admin_token',None);S.pop('results',None);S.pop('models',None);S.pop('owner',None);S.pop('report_bytes',None);reroute('login')
    except Exception:error();back();return
    with st.sidebar:
        st.markdown('## SIGNOVA V15.1');st.caption('Research intelligence · '+user)
        nav=st.radio('Workspace',['Executive overview','Respondent monitoring','Survey QR code','Sign comparison','Chapter 4 and PNG','Presentation','Pilot study','Actual study','Signage performance','Ergonomic evaluation','Descriptive statistics','Reliability analysis','Hypothesis testing','Proportion & McNemar','Correlation analysis','One-way ANOVA','Redesign recommendations','PDF Report Studio','Data quality','Data management'])
        if st.button('Logout',type='primary'):
            try:db.logout(token)
            finally:
                S.pop('admin_token',None);S.pop('results',None);S.pop('models',None);S.pop('owner',None);S.pop('report_bytes',None);S.pop('report_scope',None);reroute('home')
    if nav=='Survey QR code':research.invite();return
    if nav!='Presentation':hero(nav,'Lavender Mobility · real responses only · confidential researcher workspace')
    try:
        if st.button('Refresh results') or S.get('owner')!=token or time.monotonic()-S.get('loaded',-1e9)>30:
            rows=db.rows(token)
            S.update(dict(owner=token,loaded=time.monotonic(),results=rows,models={}))
            S.pop('report_scope',None)
        rows=S['results']
        if nav=='Respondent monitoring':counts=db.counts(token)
    except Exception:error();return
    cols=st.columns([1,2])
    if nav in ('Pilot study','Actual study'):
        mode=nav.split()[0]
        cols[0].metric('Research stage',mode)
    else:mode=cols[0].selectbox('Research stage',['Actual','Pilot'])
    selected='all' if nav in ('Presentation','Respondent monitoring') else cols[1].selectbox('Respondent',['all']+sorted({r['id'] for r in rows}),format_func=lambda x:'All respondents' if x=='all' else x)
    if nav not in ('Data management','Respondent monitoring','Presentation'):
        with st.expander('Filter completed responses by demographics'):
            filters=[(k,st.multiselect(label,ITEMS[k],key='filter'+k)) for k,label in [('q2','Age'),('q3','Education'),('q4','Driving experience')]]
        rows=[r for r in rows if all(not values or ITEMS[k][int(r['answers'][k])] in values for k,values in filters)]
        scope=' | '.join(', '.join(v.split(' / ')[0] for v in values) for k,values in filters if values)
        if scope:st.info('Active filters · '+scope)
    else:scope=''
    def model(stage):
        cache=S['models']
        if (stage,selected,scope) not in cache:
            if len(cache)>=4:cache.clear()
            cache[stage,selected,scope]=analyze(rows,stage,selected)
        return cache[stage,selected,scope]
    d=model(mode)
    if nav in ('Executive overview','Respondent monitoring','Pilot study','Actual study'):
        other=model('Pilot' if mode=='Actual' else 'Actual')
    data=charts(d)
    if nav=='Presentation':
        if not d['n']:st.info('No completed responses for this stage.')
        else:research.present(d)
        return
    st.caption('Results refresh on interaction after 30 seconds. Use Refresh results for the latest submissions.')
    st.caption('Clarity / Kejelasan = ratings 4 or 5. Earlier original-sign ratings used a general prompt. Interpret comparisons with care.')
    st.caption(f'{mode} · N = {d["n"]} completed · no demo data. Draft answer key requires supervisor verification. Pilot and Actual are separate datasets.')
    if not d['n']:st.info('No completed responses in this selection. Unavailable statistics are shown as blank.')
    if nav=='Sign comparison':research.comparison(d);return
    if nav=='Chapter 4 and PNG':
        research.exports(d,('All respondents' if selected=='all' else 'Individual respondent')+' · '+(scope or 'All demographic groups'))
        return
    if not d['n'] and nav not in ('Respondent monitoring','PDF Report Studio','Data management'):return
    sections={
        'Executive overview':[],
        'Pilot study':['ratings','pilot'], 'Actual study':['ratings'],
        'Signage performance':['accuracy','clarity','time'],
        'Ergonomic evaluation':['erg'], 'Descriptive statistics':['ratings','erg'],
        'Reliability analysis':['alpha'], 'Proportion & McNemar':['q126','changes'],
        'One-way ANOVA':['age'], 'Redesign recommendations':['review','accuracy']}
    if nav not in ('Signage performance','Pilot study','Actual study'):
        for key in sections.get(nav,[]):plot(data,key)
    if nav=='Signage performance' and d['n']:
        st.markdown('#### Accuracy ranking · all signs')
        st.caption('A = original · B = improved · Clear = rating 4 or 5')
        order=st.selectbox('Rank by',['Improved accuracy','Original accuracy','Accuracy gain'])
        def score(x):return {'Improved accuracy':x['b'],'Original accuracy':x['a'],'Accuracy gain':x['b']-x['a']}[order]
        ranked=sorted(d['signs'],key=score,reverse=True)
        z=[[v[k] for k in ('a','b','ca','cb')] for v in ranked]
        fig=go.Figure(go.Heatmap(z=z,x=['A correct','B correct','A clear','B clear'],
            y=[f"S{v['id']:02d}" for v in ranked],zmin=0,zmax=100,colorscale=['#eee7ff','#6845bd'],
            texttemplate='%{z:.1f}%',showscale=False,ygap=2,xgap=2))
        fig.update_layout(height=920,yaxis_autorange='reversed',xaxis_side='top',margin=dict(l=5,r=5,t=40,b=5))
        st.plotly_chart(fig,width='stretch')
    if nav in ('Executive overview','Hypothesis testing') and d['n']:
        with st.container(border=True):
            st.markdown('#### Findings · '+mode)
            for finding in findings(d):st.write(finding)
    if nav=='Executive overview':overview(d,other);plot(data,'ratings');plot(data,'review')
    elif nav=='Respondent monitoring':
        monitor(token,st.number_input('Actual study target · 0 hides the target',min_value=0,value=0,step=1,key='target15'))
        if target_placeholder:=S.get('target15',0):
            st.metric('Remaining actual submissions',max(0,target_placeholder-d['actual']))
        dates,undated=research.trend(rows)
        st.markdown('#### Daily submissions · Malaysia time')
        if dates:
            st.bar_chart(pd.DataFrame(dates).set_index('Date (MYT)'),stack=False,color=['#7450cc','#107f70'])
            table(dates)
        if undated:st.caption(f'{undated} completed stage records have no submission date. They remain in totals.')
        if not dates:st.caption('No dated submissions yet.')
        stage_durations=[sum(r['pageTimes'].values())/60 for r in d['rows'] if len(r['pageTimes'])==MODES[mode]]
        left,right=st.columns(2)
        left.metric(mode+' · mean saved time',fmt(sum(stage_durations)/len(stage_durations),' min') if stage_durations else '—')
        right.metric(mode+' · flagged responses',sum(r['Review']!='No flags' for r in flags(d)))
        st.caption('Snapshot below · select Refresh results to update now.')
        st.metric('Anonymous participant identities created (all)',counts['started']);st.metric('Pilot drafts (all)',counts['drafts'].get('Pilot',0));st.metric('Actual drafts (all)',counts['drafts'].get('Actual',0));overview(d,other)
    elif nav in ('Pilot study','Actual study'):
        overview(d,other)
        for key in sections[nav]:plot(data,key)
        for k,v in d['dist'].items():plot(data,k);table(v)
        if d['feedback']:st.markdown('#### Pilot feedback');table(d['feedback'])
    elif nav=='Signage performance':
        for key in sections[nav]:plot(data,key)
        table(pd.DataFrame(d['signs']).rename(columns={'a':'Original %','b':'Improved %','ca':'Clarity A %','cb':'Clarity B %','timeA':'First A (s)','timeB':'First B (s)'}));st.caption('First selection times are server-observed and include communication delay.')
    elif nav=='Ergonomic evaluation':table(d['erg']);table([{'factor':k,**v} for k,v in d['erg_tests'].items()])
    elif nav=='Descriptive statistics':
        table(d['descriptive']);st.metric('Mean saved page duration (minutes)',fmt(d['duration']));
        for k,v in d['dist'].items():plot(data,k);table(v)
    elif nav=='Reliability analysis':
        st.metric('Original clarity · Cronbach alpha','—' if d['alpha'][0] is None else f"{d['alpha'][0]:.3f}");st.metric('Improved clarity · Cronbach alpha','—' if d['alpha'][1] is None else f"{d['alpha'][1]:.3f}");st.caption('30 items per format. Alpha is conditional on measurement suitability; not evidence of unidimensionality.')
    elif nav=='Hypothesis testing':
        st.markdown('#### Anderson–Darling normality and paired t-test');table([{'measure':k,**{a:b for a,b in v.items() if a!='qq'}} for k,v in d['tests'].items()]);st.caption('AD requires at least eight nonconstant paired differences. Two-sided paired t-test; interpret with normality and study assumptions. Wilcoxon results also shown.');
        for k,v in d['tests'].items():
            if v['qq']:
                q=pd.DataFrame(v['qq'],columns=['Theoretical quantile','Observed difference']);st.markdown('#### Q–Q · '+k);st.scatter_chart(q,x='Theoretical quantile',y='Observed difference')
        st.markdown('#### Wilcoxon · paired ergonomic items');table([{'factor':k,**v} for k,v in d['erg_tests'].items()])
    elif nav=='Proportion & McNemar':
        st.markdown('#### Exact one-sided 1-proportion test');table([d['proportion']]);st.caption('Improved design vs all responses, including no preference; H0: proportion = 0.5, H1: > 0.5.');st.markdown('#### Per-sign exact McNemar · Holm correction');table(d['mcnemar'])
    elif nav=='Correlation analysis':
        st.caption('Exploratory Spearman correlation; no causal interpretation.');v=[[c['rho'] if c else None for c in r] for r in d['corr']];f=go.Figure(go.Heatmap(z=v,texttemplate='%{z:.2f}',hoverongaps=False,x=d['labels'],y=d['labels'],zmin=-1,zmax=1,colorscale='RdBu',reversescale=True));st.plotly_chart(f,width='stretch');table([{'variable 1':a,'variable 2':b,'rho':d['corr'][i][j]['rho'] if d['corr'][i][j] else None,'p':d['corr'][i][j]['sp'] if d['corr'][i][j] else None} for i,a in enumerate(d['labels']) for j,b in enumerate(d['labels']) if i<j])
    elif nav=='One-way ANOVA':st.caption('Optional exploratory comparison of accuracy gain across age groups. Inspect assumptions and group sizes.');table(d['anova']['groups']);table([{k:v for k,v in d['anova'].items() if k!='groups'}])
    elif nav=='Redesign recommendations':st.caption('Provisional original accuracy thresholds: below 50% high, 50–<75% review, otherwise monitor. Not a regulatory standard.');table(sorted(d['signs'],key=lambda x:x['a'] if x['a'] is not None else 101))
    elif nav=='PDF Report Studio':
        typ=st.selectbox('Report type',[mode,'Both','Actual' if mode=='Pilot' else 'Pilot']);st.write('A4 landscape · Power BI-inspired report · real completed data only')
        # Generate on this authenticated rerun, not in an unauthenticated separate callback.
        available=any((typ=='Both' or r['mode']==typ) and (selected=='all' or selected==r['id']) for r in rows)
        if not available:st.info('PDF generation requires at least one completed response in the report selection.')
        if st.button('Generate PDF',type='primary',disabled=not available):
            try:S['report_bytes']=report(rows,typ,selected,scope);S['report_scope']=(token,typ,selected,scope)
            except Exception:error()
        if S.get('report_scope')==(token,typ,selected,scope):st.download_button('Download PDF',S['report_bytes'],f'SIGNOVA_V15.1_{typ}.pdf','application/pdf')
    elif nav=='Data quality':
        st.caption('Review only. No exclusions. Flags cover identical answer sets within a stage, identical ratings across 60 signs, and median sign-page time below 2 seconds with at least 10 observed pages. A match cannot establish identity.')
        table(flags(d))
    elif nav=='Data management':
        st.caption('Excel uses the selected stage and respondent without demographic filters. Backups include completed responses after configured exclusions.')
        if d['n']:st.download_button('Excel · selected stage and respondent',workbook(d),'SIGNOVA_'+mode+'.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        st.caption('Private exports. Includes eligible completed responses for both stages; drafts are retained in PostgreSQL. Answer indices are zero-based. Keep backups confidential.');st.download_button('Backup completed responses (JSON)',json.dumps(rows,ensure_ascii=False,allow_nan=False),'SIGNOVA_V15.1_backup.json','application/json');st.download_button('Export coded responses (CSV)',download_csv(rows),'SIGNOVA_V15.1_responses.csv','text/csv');st.download_button('Export item timings (CSV)',timing_csv(rows),'SIGNOVA_V15.1_timings.csv','text/csv');st.download_button('Download coding dictionary',json.dumps(ITEMS,ensure_ascii=False,indent=2),'SIGNOVA_V15.1_codebook.json','application/json')

screen=S['screen']
st.html(glass_ui.styles(S.get('motion',True) and screen in ('home','entry','login','admin')))
if screen=='home':home()
elif screen=='entry':entry()
elif screen=='recovery':recovery()
elif screen=='survey':survey()
elif screen=='checkpoint':checkpoint()
elif screen=='ineligible':hero('Participation ended / Penyertaan tamat','Valid licence and voluntary consent required / Lesen sah dan persetujuan diperlukan');S.pop('code',None);back()
elif screen=='login':login()
elif screen=='admin':admin()
else:reroute('home')
