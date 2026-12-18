"""Run locally. Never upload generated secrets or share their contents."""
import getpass, hashlib, json, os, secrets
from pathlib import Path
from urllib.parse import quote, urlsplit, urlunsplit, parse_qsl, urlencode
from diagnostics import classify


def build_url(template,password):
    marker='[YOUR-DATABASE-PASSWORD]'
    if marker not in template:
        raise ValueError('Copy the Session pooler URI with its original password placeholder, not a completed URI.')
    p=urlsplit(template.replace(marker,quote(password,safe='')))
    if p.scheme!='postgresql' or not p.hostname or not p.hostname.endswith('.pooler.supabase.com') or p.port!=5432 or not p.username or not p.username.startswith('postgres.') or p.path!='/postgres':
        raise ValueError('Select the Supabase Session pooler, URI type, port 5432.')
    q=dict(parse_qsl(p.query));q['sslmode']='require'
    return urlunsplit((p.scheme,p.netloc,p.path,urlencode(q),''))

def main():
    print('SIGNOVA V15.1 | Private configuration helper. Nothing is printed or uploaded.')
    target=Path(__file__).resolve().parent/'.streamlit'/'secrets.toml'
    if target.exists():
        if input('Local secrets.toml already exists. Replace it? [y/N]: ').strip().lower()!='y':return 1
    try:
        template=getpass.getpass('Paste original Session pooler URI (with password placeholder): ').strip()
        password=getpass.getpass('Supabase DATABASE password (not admin password): ')
        if not password:raise ValueError('Database password cannot be empty.')
        url=build_url(template,password)
    except ValueError:
        print('Invalid URI or password. Copy the original Session pooler URI with the password placeholder and retry.');return 1
    try:import psycopg
    except ImportError:
        print('Install database driver first: python -m pip install "psycopg[binary]>=3.2,<4"');return 1
    try:
        with psycopg.connect(url,sslmode='require',connect_timeout=15) as c:
            for table in ('sv_participants','sv_responses','sv_drafts','sv_sessions','sv_failures'):
                c.execute('SELECT 1 FROM signova_private.'+table+' LIMIT 0')
                for privilege in ('SELECT','INSERT','UPDATE','DELETE'):
                    if not c.execute('SELECT has_table_privilege(%s,%s)',('signova_private.'+table,privilege)).fetchone()[0]:
                        print('DB-PERMISSION: Missing table privilege. No credentials file written.');return 1
        print('Database connection and five tables: PASS. No research records modified.')
    except Exception as e:
        code,detail=classify(e);print(code+': '+detail);print('No credentials file written.');return 1
    hashes={};last=None
    for user in ('Haziqah',):
        while True:
            p=getpass.getpass(f'New password for {user} (12+ characters): ')
            if len(p)>=12 and p!=last and p==getpass.getpass('Confirm password: '):break
            print('Use a password of at least 12 characters and confirm correctly.')
        salt=secrets.token_hex(24);hashes['ADMIN_'+user.upper()+'_HASH']=salt+':'+hashlib.pbkdf2_hmac('sha256',p.encode(),bytes.fromhex(salt),600000).hex();last=p
    target.parent.mkdir(exist_ok=True)
    flags=os.O_WRONLY|os.O_CREAT|os.O_TRUNC
    fd=os.open(target,flags,0o600)
    with os.fdopen(fd,'w',encoding='utf-8') as f:
        for k,v in {'DATABASE_URL':url,**hashes}.items():f.write(f'{k} = {json.dumps(v)}\n')
    print('Saved private .streamlit/secrets.toml. Open locally, copy both lines into Streamlit App settings > Secrets. NEVER upload this file or screenshot it.')
    return 0

if __name__=='__main__':raise SystemExit(main())
