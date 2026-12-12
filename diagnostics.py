"""Sanitized error codes: never log a raw exception, DSN, password or hash."""
import re

def classify(exc):
    state=getattr(exc,'sqlstate',None) or ''
    msg=str(exc).lower()  # Classification only; never print this text.
    if state in ('28P01','28000') or 'password authentication failed' in msg or 'authentication failed' in msg:
        return 'DB-AUTH', 'Database authentication failed. Check the Supabase database password and URI encoding.'
    if 'tenant or user not found' in msg or 'tenant not found' in msg:
        return 'DB-POOLER', 'Database pooler could not identify the project. Copy the Session pooler URI again.'
    if state=='42501' or 'permission denied' in msg:
        return 'DB-PERMISSION', 'Database permissions are insufficient. Check the database role and private schema.'
    if state in ('42P01','3F000') or ('relation' in msg and 'does not exist' in msg):
        return 'DB-SCHEMA', 'Required database tables are missing. Verify the existing SIGNOVA schema in Supabase.'
    if 'invalid dsn' in msg or 'invalid uri' in msg or 'invalid percent' in msg or 'invalid connection option' in msg or 'missing "="' in msg or 'invalid integer value' in msg:
        return 'DB-URI', 'Database connection string is malformed. Rebuild it from the Session pooler URI.'
    if 'ssl' in msg and ('error' in msg or 'failed' in msg or 'certificate' in msg):
        return 'DB-TLS', 'Encrypted database connection failed. Check the database connection settings.'
    if state.startswith('08') or any(s in msg for s in ('connection failed','could not connect','timeout expired','timed out','connection refused','could not translate host','network is unreachable','server closed the connection','connection is closed','too many clients','max client connections')):
        return 'DB-NETWORK', 'Database service is unreachable or busy. Check project status and pooler connectivity.'
    if state=='23505':return 'DB-CONFLICT','A conflicting record already exists. Resume the existing session.'
    if state.startswith(('22','23')):return 'DB-DATA','Database rejected an operation. Check application and schema compatibility.'
    return 'APP-ERROR','An unexpected operation failed. The administrator should check the sanitized application log.'

def safe_log(exc,operation='operation'):
    code,_=classify(exc)
    state=getattr(exc,'sqlstate',None) or '-'
    state=state if re.fullmatch(r'[A-Z0-9]{5}',str(state)) else '-'
    kind=type(exc).__name__
    kind=kind if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,80}',kind) else 'Exception'
    print(f'SIGNOVA {operation} {code} exception={kind} sqlstate={state}',flush=True)
    return code
