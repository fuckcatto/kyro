"""Optional community service: anonymous share pages and moderated declarative plugins.
Call from the free auth broker; never publishes Discord identity or SteamID.
"""
import hashlib, html, json, re, secrets, time, urllib.parse, os

def hash_token(t):return hashlib.sha256(t.encode()).hexdigest()
def init(c):
    for sql in '''CREATE TABLE IF NOT EXISTS community_sessions (token TEXT PRIMARY KEY, owner TEXT NOT NULL, expires INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS shares (id TEXT PRIMARY KEY, owner TEXT NOT NULL, data TEXT NOT NULL, expires INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS plugins (id TEXT PRIMARY KEY, owner TEXT NOT NULL, data TEXT NOT NULL, approved INTEGER NOT NULL DEFAULT 0);'''.split(';'):
        if sql.strip():c.execute(sql)
def issue(c,owner):
    init(c);t=secrets.token_urlsafe(32);c.execute('INSERT INTO community_sessions VALUES(?,?,?)',(hash_token(t),owner,int(time.time())+86400*30));return t

def owner(c,t):
    row=c.execute('SELECT owner FROM community_sessions WHERE token=? AND expires>?',(hash_token(t),int(time.time()))).fetchone()
    if not row:raise ValueError('Reconnect Discord to use community features.')
    return row[0]
def manifest(p):
    if not isinstance(p,dict):raise ValueError('Invalid plugin')
    pid=str(p.get('id',''));name=str(p.get('name','')).strip();f=p.get('filter',{})
    if not re.fullmatch(r'[a-z0-9][a-z0-9.-]{1,63}',pid) or not 1<=len(name)<=80 or not isinstance(f,dict) or set(f)-{'installed','minHours','maxHours'}:raise ValueError('Invalid plugin manifest')
    if any((not isinstance(v,bool) if k=='installed' else isinstance(v,bool) or not isinstance(v,(int,float)) or not 0<=v<=100000) for k,v in f.items()):raise ValueError('Invalid plugin filter')
    return {'id':pid,'name':name,'filter':f}
def snapshot(d):
    def integer(x):
        if isinstance(x,bool) or not isinstance(x,int) or not 0<=x<=10_000_000:raise ValueError('Invalid statistic')
        return x
    return {k:integer(d.get(k,0)) for k in ('games','hours','completed','achievements')}
def action(c,path,d,origin):
    init(c); now=int(time.time())
    if path=='/steam/community/plugins':return {'plugins':[json.loads(r[0]) for r in c.execute('SELECT data FROM plugins WHERE approved=1 LIMIT 200')]}
    uid=owner(c,str(d.get('session','')))
    if path=='/steam/community/share':
        c.execute('DELETE FROM shares WHERE expires<?',(now,))
        if c.execute('SELECT count(*) FROM shares WHERE owner=?',(uid,)).fetchone()[0]>=20:raise ValueError('Delete an existing share first.')
        i=secrets.token_urlsafe(16);c.execute('INSERT INTO shares VALUES(?,?,?,?)',(i,uid,json.dumps(snapshot(d.get('stats',{}))),now+30*86400));return {'id':i,'url':origin+'/steam/share/'+i}
    if path=='/steam/community/delete-share':
        c.execute('DELETE FROM shares WHERE id=? AND owner=?',(str(d.get('id','')),uid));return {'ok':True}
    if path=='/steam/community/publish':
        p=manifest(d.get('manifest'));i=p['id'];row=c.execute('SELECT owner FROM plugins WHERE id=?',(i,)).fetchone()
        if row and row[0]!=uid:raise ValueError('Plugin ID already in use.')
        if not row and c.execute('SELECT count(*) FROM plugins WHERE owner=?',(uid,)).fetchone()[0]>=20:raise ValueError('Plugin limit reached.')
        c.execute('INSERT OR REPLACE INTO plugins VALUES(?,?,?,0)',(i,uid,json.dumps(p)));return {'status':'pending-review'}
    if path=='/steam/community/revoke':c.execute('DELETE FROM community_sessions WHERE token=?',(hash_token(str(d.get('session',''))),));return {'ok':True}
    raise ValueError('Unknown community action')
def page(c,i):
    init(c);r=c.execute('SELECT data FROM shares WHERE id=? AND expires>?',(i,int(time.time()))).fetchone()
    if not r:return None
    d=snapshot(json.loads(r[0]));cards=''.join(f'<div><small>{label}</small><strong>{d[k]:,}</strong></div>' for k,label in [('games','Games'),('hours','Known hours'),('completed','Completed games'),('achievements','Unlocked achievements')]);download=os.getenv('FORMLINE_STEAM_DOWNLOAD_URL','');link=f'<a href="{html.escape(download,quote=True)}">Download Formline — Steam</a>' if urllib.parse.urlsplit(download).scheme=='https' else '<p>App download link not configured.</p>'
    return f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Formline — Steam recap</title><style>body{{margin:0;background:#0b0b0c;color:#efeeeb;font:15px system-ui;display:grid;place-items:center;min-height:100vh}}main{{max-width:700px;width:90%;padding:24px;box-sizing:border-box}}h1{{font-size:42px;letter-spacing:-2px}}p,small{{color:#a4a4aa}}section{{display:grid;grid-template-columns:repeat(2,1fr);gap:12px;margin:24px 0}}section div{{border:1px solid #2b2b30;border-radius:12px;background:#171719;padding:20px}}strong{{display:block;font-size:32px}}a{{display:inline-block;background:#efeeeb;color:#111;padding:12px 18px;border-radius:8px;text-decoration:none;font-weight:700}}</style><main><p>formline. / steam</p><h1>Gaming recap.</h1><section>{cards}</section>{link}<p>Anonymous, user-shared snapshot. Not live or independently verified.</p></main></html>'
