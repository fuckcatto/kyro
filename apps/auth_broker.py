"""Free Formline Discord identity pairing service. Run behind HTTPS reverse proxy.
No Discord access or refresh tokens are persisted or returned to the desktop.
"""
import community
from contextlib import contextmanager
import hashlib, hmac, json, os, secrets, sqlite3, time, urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
ORIGIN=os.getenv('FORMLINE_FREE_AUTH_ORIGIN','').rstrip('/')
CLIENT=os.getenv('DISCORD_CLIENT_ID',''); SECRET=os.getenv('DISCORD_CLIENT_SECRET','')
DB=os.getenv('FORMLINE_AUTH_DB','free-auth.sqlite3'); TTL=600
CALLBACK=ORIGIN+'/steam/auth/callback'
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
@contextmanager
def db():
 c=sqlite3.connect(DB,timeout=5);c.row_factory=sqlite3.Row
 try:
  with c:
   c.execute('CREATE TABLE IF NOT EXISTS pairs (pair TEXT PRIMARY KEY, keyhash TEXT NOT NULL, state TEXT UNIQUE NOT NULL, expires INTEGER NOT NULL, status TEXT NOT NULL, user TEXT)');yield c
 finally:c.close()
def begin():
 pair=secrets.token_hex(16);key=secrets.token_urlsafe(32);state=secrets.token_urlsafe(32)
 with db() as c:
  c.execute('DELETE FROM pairs WHERE expires < ?', (int(time.time()),))
  if c.execute('SELECT count(*) FROM pairs').fetchone()[0]>=5000:raise ValueError('Sign-in service busy. Retry shortly.')
  c.execute('INSERT INTO pairs VALUES (?,?,?,?,?,NULL)',(pair,digest(key),state,int(time.time())+TTL,'pending'))
 url='https://discord.com/oauth2/authorize?'+urllib.parse.urlencode({'client_id':CLIENT,'redirect_uri':CALLBACK,'response_type':'code','scope':'identify','state':state,'prompt':'consent'})
 return {'pair':pair,'key':key,'url':url}
def poll(pair,key):
 with db() as c:
  c.execute('BEGIN IMMEDIATE')
  r=c.execute('SELECT * FROM pairs WHERE pair=?',(pair,)).fetchone()
  if not r or r['expires']<time.time() or not hmac.compare_digest(r['keyhash'],digest(key)):return {'status':'expired'}
  if r['status']=='connected':
   u=json.loads(r['user']);c.execute('DELETE FROM pairs WHERE pair=?',(pair,));return {'status':'connected','user':u,'session':community.issue(c,u['id'])}
  return {'status':r['status']}
def cancel(pair,key):
 with db() as c:
  r=c.execute('SELECT keyhash FROM pairs WHERE pair=?',(pair,)).fetchone()
  if r and hmac.compare_digest(r['keyhash'],digest(key)):c.execute('DELETE FROM pairs WHERE pair=?',(pair,))
 return {'ok':True}
def discord_user(code):
 data=urllib.parse.urlencode({'client_id':CLIENT,'client_secret':SECRET,'grant_type':'authorization_code','code':code,'redirect_uri':CALLBACK}).encode()
 with urllib.request.urlopen(urllib.request.Request('https://discord.com/api/v10/oauth2/token',data=data,headers={'Content-Type':'application/x-www-form-urlencoded'}),timeout=15) as r:auth=json.load(r)
 access=auth['access_token']
 try:
  with urllib.request.urlopen(urllib.request.Request('https://discord.com/api/v10/users/@me',headers={'Authorization':'Bearer '+access,'User-Agent':'FormlineSteam/0.1'}),timeout=15) as r:u=json.load(r)
  return {k:u.get(k) for k in ('id','username','global_name','avatar')}
 finally:
  try:
   body=urllib.parse.urlencode({'client_id':CLIENT,'client_secret':SECRET,'token':access,'token_type_hint':'access_token'}).encode()
   urllib.request.urlopen(urllib.request.Request('https://discord.com/api/v10/oauth2/token/revoke',data=body,headers={'Content-Type':'application/x-www-form-urlencoded'}),timeout=10).close()
  except OSError:pass
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def send(self,n,obj,html=False):
  raw=obj.encode() if html else json.dumps(obj).encode();self.send_response(n);self.send_header('Content-Type','text/html; charset=utf-8' if html else 'application/json');self.send_header('Content-Length',str(len(raw)));self.send_header('Cache-Control','no-store');self.send_header('Referrer-Policy','no-referrer');self.end_headers();self.wfile.write(raw)
 def do_POST(self):
  try:
   n=int(self.headers.get('Content-Length','0'))
   if not 0<=n<=16000:raise ValueError('Invalid request')
   d=json.loads(self.rfile.read(n) or b'{}')
   if self.path=='/steam/auth/begin':return self.send(200,begin())
   if self.path=='/steam/auth/cancel':return self.send(200,cancel(str(d.get('pair','')),str(d.get('key',''))))
   if self.path=='/steam/auth/poll':return self.send(200,poll(str(d.get('pair','')),str(d.get('key',''))))
   if self.path.startswith('/steam/community/'):
    with db() as c:return self.send(200,community.action(c,self.path,d,ORIGIN))
   self.send(404,{'error':'Not found'})
  except (ValueError,TypeError) as e:self.send(400,{'error':str(e)})
  except (OSError,sqlite3.Error):self.send(503,{'error':'Service temporarily unavailable.'})
 def do_GET(self):
  u=urllib.parse.urlsplit(self.path);q=urllib.parse.parse_qs(u.query)
  if u.path.startswith('/steam/share/'):
   with db() as c:page=community.page(c,u.path.rsplit('/',1)[1])
   return self.send(200,page,True) if page else self.send(404,{'error':'Share unavailable'})
  if u.path!='/steam/auth/callback':return self.send(404,{'error':'Not found'})
  state=q.get('state',[''])[0];code=q.get('code',[''])[0]
  with db() as c:
   c.execute('BEGIN IMMEDIATE')
   r=c.execute('SELECT * FROM pairs WHERE state=? AND expires>? AND status=?',(state,int(time.time()),'pending')).fetchone()
   if not r:return self.send(400,'<h1>Connection expired.</h1><p>Start again from Formline.</p>',True)
   c.execute('UPDATE pairs SET status=? WHERE pair=?',('processing',r['pair']))
  try:
   if not code:raise ValueError('No code')
   user=discord_user(code)
   with db() as c:
    changed=c.execute('UPDATE pairs SET status=?,user=? WHERE pair=? AND expires>? AND status=?',('connected',json.dumps(user),r['pair'],int(time.time()),'processing')).rowcount
   if not changed:return self.send(400,'<h1>Connection expired or cancelled.</h1><p>Start again from Formline.</p>',True)
   self.send(200,'<h1>Discord connected.</h1><p>You can return to Formline — Steam.</p>',True)
  except (OSError,ValueError,KeyError):
   with db() as c:c.execute('DELETE FROM pairs WHERE pair=?',(r['pair'],))
   self.send(400,'<h1>Connection not finished.</h1><p>Start again from the app.</p>',True)
if __name__=='__main__':
 if not ORIGIN.startswith('https://') or not CLIENT or not SECRET:raise SystemExit('Set HTTPS origin, Discord client ID and client secret on the server.')
 ThreadingHTTPServer(('127.0.0.1',int(os.getenv('PORT','8788'))),Handler).serve_forever()
