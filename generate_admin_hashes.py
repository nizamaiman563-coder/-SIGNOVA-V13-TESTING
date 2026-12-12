import getpass,hashlib,secrets
print('Generate new distinct administrator passwords (12+ characters). Output is for Streamlit Secrets only.')
last=None
for user in ('Haziqah','Nizam'):
    while True:
        p=getpass.getpass(f'New password for {user}: ')
        if len(p)>=12 and p!=last and p==getpass.getpass('Confirm password: '):break
        print('Use a distinct password, at least 12 characters, and confirm it.')
    salt=secrets.token_hex(24);h=hashlib.pbkdf2_hmac('sha256',p.encode(),bytes.fromhex(salt),600000).hex()
    print(f'ADMIN_{user.upper()}_HASH = "{salt}:{h}"');last=p
print('Do not share the output or commit it to GitHub.')
