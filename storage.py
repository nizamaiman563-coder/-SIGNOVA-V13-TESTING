"""Persistent PostgreSQL storage. No local fallback. Compatible with V12 schema."""
import hashlib, hmac, json, re, secrets, time, math
from contextlib import contextmanager
from analysis_engine import PAGES, ITEMS, clean

PAGE_KEYS=[[f'q{t["q"]}'+(f'_{i}' if t['kind']=='grid' else '') for t in p['items'] for i in range(len(t['rows']) if t['kind']=='grid' else 1)] for p in PAGES]
MODES={'Pilot':64,'Actual':63}
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def valid_code(s):return isinstance(s,str) and bool(re.fullmatch(r'[A-Za-z0-9_-]{43}',s))
def valid_hash(s):return isinstance(s,str) and bool(re.fullmatch(r'[0-9a-f]{48}:[0-9a-f]{64}',s))
def password_ok(p,h):
    salt,key=h.split(':');return hmac.compare_digest(hashlib.pbkdf2_hmac('sha256',p.encode(),bytes.fromhex(salt),600000).hex(),key)
def blank(mode):return {'mode':mode,'index':0,'answers':{},'times':{},'pageTimes':{}}
def number(x):return type(x) in (int,float) and math.isfinite(x) and 0<=x<=604800
from functools import lru_cache
try:
    from psycopg_pool import ConnectionPool
except ModuleNotFoundError as exc:
    if exc.name != "psycopg_pool":raise
    ConnectionPool=None

@lru_cache(maxsize=1)
def connection_pool(url):
    return ConnectionPool(url, min_size=0, max_size=5, max_idle=90, timeout=16,
                          kwargs=dict(sslmode="require", connect_timeout=12, prepare_threshold=None),
                          check=ConnectionPool.check_connection)

class DB:
    def __init__(self,url,exclude=()):self.url=url;self.exclude=set(exclude)
    @contextmanager
    def tx(self):
        if ConnectionPool is None:
            import psycopg
            with psycopg.connect(self.url,sslmode="require",connect_timeout=12) as c:
                yield c
            return
        with connection_pool(self.url).connection() as c:
            yield c
    def health(self):
        with self.tx() as c:c.execute('SELECT 1 FROM signova_private.sv_responses LIMIT 1').fetchall()
    def _lock(self,c,code):
        if not valid_code(code):raise ValueError('Invalid recovery code.')
        rid=digest(code)[:32]
        if not c.execute('SELECT id FROM signova_private.sv_participants WHERE id=%s FOR UPDATE',(rid,)).fetchone():raise ValueError('Recovery code not found.')
        return rid
    def _done(self,c,rid):return {r[0] for r in c.execute('SELECT mode FROM signova_private.sv_responses WHERE id=%s',(rid,)).fetchall()}
    def _draft(self,c,rid,mode):
        r=c.execute('SELECT payload FROM signova_private.sv_drafts WHERE id=%s AND mode=%s',(rid,mode)).fetchone();return json.loads(r[0]) if r else blank(mode)
    def new(self):
        code=secrets.token_urlsafe(32);rid=digest(code)[:32]
        with self.tx() as c:c.execute('INSERT INTO signova_private.sv_participants VALUES (%s,%s)',(rid,int(time.time())))
        return code
    def journey(self,code):
        with self.tx() as c:
            rid=self._lock(c,code);done=self._done(c,rid);mode='Actual' if 'Pilot' in done else 'Pilot';return done,None if 'Actual' in done else self._draft(c,rid,mode)
    def partial(self,code,mode,index,key,value,timing):
        if mode not in MODES or not 0<index<MODES[mode] or key not in PAGE_KEYS[index]:
            raise ValueError("Invalid draft.")
        if type(value) is not int or not 0<=value<len(ITEMS[key]):raise ValueError("Invalid selection.")
        with self.tx() as c:
            rid=self._lock(c,code)
            done=self._done(c,rid)
            if mode in done or (mode=='Actual' and 'Pilot' not in done):raise ValueError("Stage changed.")
            draft=self._draft(c,rid,mode)
            if draft['index']!=index or draft['answers'].get('q1')!='0':raise ValueError("Resume the current page.")
            draft.setdefault('pending',{})[key]=value
            draft.setdefault('pending_times',{})[key]=timing
            c.execute("UPDATE signova_private.sv_drafts SET payload=%s WHERE id=%s AND mode=%s",
                      (json.dumps(draft,allow_nan=False),rid,mode))
    def save(self,code,mode,index,answers,times,elapsed):
        if mode not in MODES or type(index) is not int or not 0<=index<MODES[mode]:raise ValueError('Invalid page.')
        required=PAGE_KEYS[index]
        if set(answers)!=set(required) or any(type(v) is not str or v not in [str(i) for i in range(len(ITEMS[k]))] for k,v in answers.items()):raise ValueError('Complete every question.')
        if index==0 and answers.get('q1')!='0':raise ValueError('Consent and valid licence are required.')
        with self.tx() as c:
            rid=self._lock(c,code);done=self._done(c,rid)
            if mode in done:return 'completed'
            if mode=='Actual' and 'Pilot' not in done:raise ValueError('Complete Pilot first.')
            d=self._draft(c,rid,mode)
            if d['index']==index+1 and all(d['answers'].get(k)==v for k,v in answers.items()):return 'saved'
            if d['index']!=index:raise ValueError('Progress changed in another session. Resume from the home page.')
            d['answers'].update(answers);d['times'].update({k:{f:v for f,v in t.items() if f in ('first','last','changes') and number(v)} for k,t in times.items() if k in required and isinstance(t,dict)})
            if number(elapsed):d['pageTimes'][str(index)]=elapsed
            d.pop('pending',None);d.pop('pending_times',None)
            d['index']=index+1
            c.execute('INSERT INTO signova_private.sv_drafts VALUES (%s,%s,%s,%s) ON CONFLICT(id,mode) DO UPDATE SET idx=excluded.idx,payload=excluded.payload',(rid,mode,d['index'],json.dumps(d,allow_nan=False)))
            return 'saved'
    def finish(self,code,mode):
        if mode not in MODES:raise ValueError('Invalid stage.')
        with self.tx() as c:
            rid=self._lock(c,code);done=self._done(c,rid)
            if mode in done:return
            if mode=='Actual' and 'Pilot' not in done:raise ValueError('Complete Pilot first.')
            d=self._draft(c,rid,mode)
            if d['index']!=MODES[mode]:raise ValueError('Complete all pages first.')
            rec=clean([{'id':rid,'mode':mode,'version':11,'complete':True,**{k:d[k] for k in ('answers','times','pageTimes')}}])[0]
            rec['submitted']=int(time.time())
            c.execute('INSERT INTO signova_private.sv_responses VALUES (%s,%s,%s) ON CONFLICT(id,mode) DO NOTHING',(rid,mode,json.dumps(rec,allow_nan=False)))
            c.execute('DELETE FROM signova_private.sv_drafts WHERE id=%s AND mode=%s',(rid,mode))
    def login(self,user,pw,admins):
        now=int(time.time());bucket='admin-login-global'
        with self.tx() as c:
            c.execute('INSERT INTO signova_private.sv_failures VALUES (%s,0,%s) ON CONFLICT(bucket) DO NOTHING',(bucket,now+300))
            attempts,expires=c.execute('SELECT attempts,expires FROM signova_private.sv_failures WHERE bucket=%s FOR UPDATE',(bucket,)).fetchone()
            if expires<=now:attempts,expires=0,now+300
            if attempts>=10:return None,'Too many login attempts. Try again in five minutes.'
            correct=password_ok(pw[:1024],admins['Haziqah']) and user=='Haziqah'
            if not correct:
                c.execute('UPDATE signova_private.sv_failures SET attempts=%s,expires=%s WHERE bucket=%s',(attempts+1,expires,bucket));return None,'Incorrect username or password.'
            token=secrets.token_urlsafe(32);c.execute('DELETE FROM signova_private.sv_failures WHERE bucket=%s',(bucket,));c.execute('DELETE FROM signova_private.sv_sessions WHERE expires<=%s',(now,));c.execute('INSERT INTO signova_private.sv_sessions VALUES (%s,%s,%s)',(digest(token),user,now+28800));return token,None
    def _admin(self,c,token):
        if not valid_code(token):raise PermissionError('Researcher login required.')
        r=c.execute('SELECT username FROM signova_private.sv_sessions WHERE token=%s AND expires>%s',(digest(token),int(time.time()))).fetchone()
        if not r or r[0]!='Haziqah':raise PermissionError('Researcher session expired.')
        return r[0]
    def authorized(self,token):
        with self.tx() as c:return self._admin(c,token)
    def logout(self,token):
        if valid_code(token):
            with self.tx() as c:c.execute('DELETE FROM signova_private.sv_sessions WHERE token=%s',(digest(token),))
    def rows(self,token):
        with self.tx() as c:
            self._admin(c,token)
            records=[]
            for rid,mode,payload in c.execute('SELECT id,mode,payload FROM signova_private.sv_responses').fetchall():
                if rid in self.exclude or rid.upper().startswith(('DEMO-','TEST-','SAMPLE-')):continue
                row=json.loads(payload)
                if row.get('id')!=rid or row.get('mode')!=mode:raise ValueError('Response mismatch.')
                if row.get('complete') is True:records.append(row)
            return clean(records)
    def counts(self,token):
        with self.tx() as c:
            self._admin(c,token)
            valid=" WHERE id <> ALL(%s::text[]) AND upper(id) !~ '^(DEMO|TEST|SAMPLE)-'"
            params=(list(self.exclude),)
            return {'started':c.execute('SELECT count(*) FROM signova_private.sv_participants'+valid,params).fetchone()[0],
                    'drafts':dict(c.execute('SELECT mode,count(*) FROM signova_private.sv_drafts'+valid+' GROUP BY mode',params).fetchall())}
    def live(self,token):
        with self.tx() as c:
            self._admin(c,token)
            return dict(c.execute("""SELECT mode,count(*) FROM signova_private.sv_responses
                WHERE id <> ALL(%s::text[]) AND upper(id) !~ '^(DEMO|TEST|SAMPLE)-'
                AND (payload::jsonb)->>'id'=id AND (payload::jsonb)->>'mode'=mode
                AND (payload::jsonb) @> '{"complete":true,"version":11}'
                AND NOT (payload::jsonb @> '{"demo":true}' OR payload::jsonb @> '{"test":true}'
                  OR payload::jsonb @> '{"is_demo":true}' OR payload::jsonb @> '{"synthetic":true}'
                  OR payload::jsonb @> '{"sample":true}') GROUP BY mode""",(list(self.exclude),)).fetchall())
