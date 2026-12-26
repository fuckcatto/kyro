import os, sys, json, secrets, threading, time, webbrowser, urllib.request, urllib.parse, urllib.error, re, subprocess
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import desktop, automation, steam, extensions as ext, base64, community, math, logging, native_achievements
ROOT=Path(getattr(sys,'_MEIPASS',Path(__file__).parent)); HOME=Path(os.getenv('LOCALAPPDATA',Path.home()/'.local/share'))/'KyroHub'; HOME.mkdir(parents=True,exist_ok=True)
desktop.prepare(HOME)
STATE=HOME/'state.json'; lock=threading.RLock(); token=secrets.token_urlsafe(24)
DEFAULT={'games':[],'achievements':{},'ratings':{},'wishlist':[],'completionTimes':{},'settings':{'launchWithSteam':False,'spoilers':False,'autoSync':True,'trackSessions':True},'discord':None,'plugins':[],'history':[],'metadata':{},'sessions':[], 'activeSession':None,'artwork':{},'shareLinks':[],'presenceConfig':{'showGame':True,'showElapsed':True,'showProgress':True},'accountProfiles':{}}
def reject_invalid(value):
    raise ValueError('Invalid number')

def load():
    base=json.loads(json.dumps(DEFAULT))
    try:
        loaded=json.loads(STATE.read_text(encoding='utf-8-sig'),parse_constant=reject_invalid)
        if not isinstance(loaded,dict):raise ValueError('Invalid state')
        for k,v in loaded.items():
            if k not in base or base[k] is None or isinstance(v,type(base[k])):base[k]=v
        base['settings']={**DEFAULT['settings'],**base['settings']}
        base['presenceConfig']={**DEFAULT['presenceConfig'],**base['presenceConfig']}
    except ValueError:
        if STATE.exists():
            STATE.replace(STATE.with_name('state-invalid-'+str(time.time_ns())+'.json'))
    except FileNotFoundError:pass
    base['games']=[g for g in base['games'] if isinstance(g,dict) and isinstance(g.get('name'),str)
                   and isinstance(g.get('id'),str) and g['id'].isdigit()]
    base['metadata']={k:v for k,v in base['metadata'].items() if isinstance(v,dict)}
    base['achievements']={k:v for k,v in base['achievements'].items() if isinstance(v,list) and
        all(isinstance(x,dict) and isinstance(x.get('id'),str) and isinstance(x.get('name'),str) for x in v)}
    base['sessions']=[x for x in base['sessions'] if isinstance(x,dict) and isinstance(x.get('app'),str)
                      and isinstance(x.get('start'),int) and isinstance(x.get('end'),int)]
    return base
state=load(); credentials={'key':os.getenv('STEAM_WEB_API_KEY',''),'sid':state.get('onlineSteamId'),'grid':os.getenv('STEAMGRIDDB_API_KEY',''),'community':''}; pending=None
try:
    PUBLIC_CONFIG=json.loads((ROOT/'steam-config.json').read_text(encoding='utf-8-sig'))
except (OSError,ValueError):PUBLIC_CONFIG={}
def auth_origin():
    origin=os.getenv('FORMLINE_FREE_AUTH_ORIGIN',PUBLIC_CONFIG.get('origin','')).rstrip('/')
    u=urllib.parse.urlsplit(origin)
    return origin if u.scheme=='https' and u.hostname and not (u.username or u.password or u.path or u.query or u.fragment) else ''

def save():
    with lock:
        p=STATE.with_suffix('.tmp');p.write_text(json.dumps(state,ensure_ascii=False,separators=(',',':'),allow_nan=False),encoding='utf-8');p.replace(STATE)

def safe_id(x):
    x=str(x)
    if not re.fullmatch(r'\d{1,12}',x):raise ValueError('Invalid App ID')
    return x

def view_state():
    return {**{k:v for k,v in state.items() if k!='accountProfiles'},'components':desktop.status.copy(),'connection':{'steamConfigured':bool(credentials['key'] and credentials['sid']), 'steamId':credentials['sid'], 'publicSync':state.get('publicSync','pending'), 'discordConnected':bool(credentials['community']), 'serviceConfigured':bool(auth_origin()), 'windows':os.name=='nt'}}

def sync(online=False):
    data=steam.scan(); detected=data['steamid']; previous=credentials['sid'] or state.get('lastLocalSteamId')
    if not credentials['key'] and detected and previous and previous!=detected:
        fields=('games','achievements','history','ratings','wishlist','sessions')
        profiles=state.setdefault('accountProfiles',{})
        profiles[previous]={k:state[k] for k in fields}
        restored=profiles.pop(detected,{})
        for k in fields:state[k]=restored.get(k,{} if isinstance(DEFAULT[k],dict) else [])
        for m in state['metadata'].values():m.pop('rarityUpdated',None)
        state['activeSession']=None;state['publicSync']='pending';state.pop('onlineSteamId',None)
    credentials['sid']=detected if detected and not credentials['key'] else previous or detected
    local={g['id']:g for g in data['games']}; old={g['id']:dict(g) for g in state['games']}
    if online:
        if not credentials['key'] or not credentials['sid']:raise ValueError('Enter a Steam Web API key and select a Steam account.')
        remote={g['id']:{**g,'owned':True} for g in steam.owned(credentials['key'],credentials['sid'])}
        if state.get('onlineSteamId') and state['onlineSteamId']!=credentials['sid']:
            state['achievements']={};state['history']=[]
        for k,g in local.items():
            r=remote.get(k,{**g,'owned':None})
            remote[k]={**r,**{a:b for a,b in g.items() if b is not None and a not in ('last','name','minutes')},'last':max(r.get('last') or 0,g.get('last') or 0)}
        state['games']=list(remote.values());state['onlineSteamId']=credentials['sid'];state['lastOnlineSync']=int(time.time())
    elif data['path']:
        for g in old.values():g['installed']=False;g.pop('folder',None)
        for k,g in local.items():
            prev=old.get(k,{})
            old[k]={**prev,**{a:b for a,b in g.items() if b is not None and (a!='minutes' or prev.get('minutes') is None or b>=prev['minutes'])},'last':max(prev.get('last') or 0,g.get('last') or 0)}
        state['games']=[g for g in old.values() if g.get('installed') or g.get('owned') is not None or g.get('minutes') is not None or g.get('cached')]
    for g in data['games']:
        if g.get('cachedRating') is not None:
            m=state['metadata'].setdefault(g['id'],{});m.setdefault('rating',g['cachedRating']);m.setdefault('ratingSource','Steam client cache')
    if detected:state['lastLocalSteamId']=detected
    state['steam']={k:v for k,v in data.items() if k!='games'};state['lastLocalSync']=int(time.time());save();return view_state()

def broker(path,body):
    origin=auth_origin()
    if not origin.startswith('https://') or urllib.parse.urlsplit(origin).path:raise ValueError('Free Discord authentication service is not configured.')
    req=urllib.request.Request(origin+path,data=json.dumps(body).encode(),headers={'Content-Type':'application/json'},method='POST')
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):return None
    try:
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=15) as r:return json.loads(r.read(100000))
    except urllib.error.HTTPError as e:
        if e.code==404:raise ValueError('Discord connection service is not available yet. Please try again later.') from e
        raise ValueError('Formline service unavailable (HTTP %s). Try again later.'%e.code) from e

achievement_lock=threading.Lock()

def achievement_request(action,d):
    app=safe_id(d['id'])
    with lock:
        if not any(g['id']==app for g in state['games']):raise ValueError('Select a game in your library.')
        sid=credentials['sid'];root=steam.root()
        if not sid or not root:raise ValueError('Open Steam and sign in, then refresh your library.')
    mode='write' if action=='achievement-write' else 'read'
    ids=d.get('ids');target=d.get('target')
    if mode=='write':
        if d.get('account')!=sid:raise ValueError('Steam account changed. Refresh and confirm again.')
        if d.get('confirmed') is not True or type(target) is not bool:raise ValueError('Confirm the requested achievement changes first.')
        if (not isinstance(ids,list) or not ids or len(ids)>100000 or any(not isinstance(i,str) or len(i)>1024 for i in ids)):raise ValueError('Invalid achievement selection.')
    if not achievement_lock.acquire(blocking=False):raise ValueError('Another Steam achievement request is running. Try again in a moment.')
    try:
        result=native_achievements.invoke(root,app,sid,mode,ids,target)
        fresh=result['achievements']
        with lock:
            if sid!=credentials['sid']:raise ValueError('Steam account changed. Refresh your library first.')
            old={x['id']:x for x in state['achievements'].get(app,[]) if isinstance(x,dict) and 'id' in x}
            for x in fresh:
                prev=old.get(x['id'],{})
                if x.get('rarity') is None:x['rarity']=prev.get('rarity')
                if not x.get('icon'):x['icon']=prev.get('icon','')
                if 'unlocked' in prev and prev['unlocked']!=x['unlocked']:state['history'].append({'app':app,'id':x['id'],'name':x['name'],'unlocked':x['unlocked'],'time':int(time.time())})
            state['history']=state['history'][-10000:];state['achievements'][app]=fresh;save()
        return result if mode=='write' else fresh
    finally:achievement_lock.release()

def handle(action,d):
    global pending
    if action=='retry-components':
        threading.Thread(target=desktop.install,args=(HOME,),daemon=True).start()
        return {'ok':True}
    if action=='logs' and os.name=='nt':
        os.startfile(str(HOME))
        return {'ok':True}
    if action=='sync':
        result=sync(bool(d.get('online')) and bool(credentials['key']))
        resync.set();wake.set();return result
    if action=='visible-games':
        ids=[safe_id(i) for i in d.get('ids',[])[:48]]; allowed={g['id'] for g in state['games']}
        priorities[:]=list(dict.fromkeys([i for i in ids if i in allowed]+priorities))[:48];wake.set();return {'ok':True}
    if action=='prioritize':
        app=safe_id(d['id'])
        if not any(g['id']==app for g in state['games']):raise ValueError('Game not found')
        priorities[:] = ([app]+[x for x in priorities if x!=app])[:48];wake.set();return {'ok':True}
    if action=='discord-cancel':
        old=pending;pending=None
        if old:
            try:broker('/steam/auth/cancel',{'pair':old['pair'],'key':old['key']})
            except (OSError,ValueError):pass
        return {'ok':True}
    if action=='launch-game':
        app=safe_id(d['id']);g=next((g for g in state['games'] if g['id']==app),None)
        if not g:raise ValueError('Game not found in your library.')
        if not d.get('store') and not g.get('installed'):raise ValueError('This game is not installed.')
        if os.name!='nt':raise ValueError('Launching Steam games is supported on Windows.')
        os.startfile(('steam://store/' if d.get('store') else 'steam://run/')+app);return {'ok':True}
    if action=='credentials':
        key=d.get('key','').strip();sid=d.get('sid','').strip()
        if key and not re.fullmatch(r'[A-Fa-f0-9]{32}',key):raise ValueError('Invalid Steam API key format.')
        if sid and not re.fullmatch(r'\d{17}',sid):raise ValueError('Invalid Steam account ID.')
        new_sid=sid or credentials['sid'];previous=credentials.copy()
        credentials.update(key=key or credentials['key'],sid=new_sid)
        try:return sync(True)
        except Exception:
            credentials.update(previous);raise
    if action in ('achievements','achievement-write'):return achievement_request(action,d)
    if action=='free-dlc':
        aid=safe_id(d['id']);ids=state['metadata'].get(aid,{}).get('dlc',[])[:30];return ext.free_dlc(ids)
    if action=='open-store':
        aid=safe_id(d['id']);webbrowser.open('https://store.steampowered.com/app/'+aid+'/');return {'ok':True}
    if action=='art-community':
        aid=safe_id(d['id']);webbrowser.open('https://www.steamgriddb.com/steam/'+aid);return {'ok':True}
    if action=='metadata':
        app=safe_id(d['id']);m=ext.store(app)
        with lock:
            state['metadata'][app]={**state['metadata'].get(app,{}),**m};save();return state['metadata'][app]
    if action=='grid-key':
        credentials['grid']=str(d.get('key','')).strip();return {'ok':True}
    if action=='art-list':
        app=safe_id(d['id']);return ext.art_list(credentials['sid'],app)
    if action=='art-search':return ext.sgdb(safe_id(d['id']),d['kind'],credentials['grid'])
    if action in ('art-upload','art-apply'):
        app=safe_id(d['id']);kind=d['kind']
        if desktop.status.get('PIL')!='ready':raise ValueError('Artwork editing needs Pillow. Retry optional downloads in Settings.')
        if action=='art-apply':
            url=d['url']
            if not ext.valid_art_url(url):raise ValueError('Unsupported artwork URL.')
            data=ext.get(url,limit=8_000_000)
        else:data=base64.b64decode(d['data'],validate=True)
        result=ext.art_write(credentials['sid'],app,kind,data,HOME/'artwork-backup');state['artwork'][app]=result;save();return result
    if action=='art-preview':
        app=safe_id(d['id']);kind=d['kind'];name=ext.art_list(credentials['sid'],app).get(kind)
        if not name:raise ValueError('No custom artwork.')
        path=ext.grid_dir(credentials['sid'])/name
        if path.stat().st_size>8_000_000:raise ValueError('Artwork too large to preview.')
        if path.is_symlink():raise ValueError('Linked artwork is unavailable.')
        mime={'.png':'png','.jpg':'jpeg','.jpeg':'jpeg','.ico':'x-icon','.webp':'webp'}[path.suffix]
        return {'url':'data:image/'+mime+';base64,'+base64.b64encode(path.read_bytes()).decode()}
    if action=='presence-config':
        cid=str(d.get('clientId','')).strip()
        if cid and not re.fullmatch(r'\d{17,22}',cid):raise ValueError('Invalid Discord application ID.')
        state['presenceConfig']={'clientId':cid,'showGame':bool(d.get('showGame')),'showElapsed':bool(d.get('showElapsed')),'showProgress':bool(d.get('showProgress'))};save();return view_state()
    if action=='rate':state['ratings'][safe_id(d['id'])]=max(0,min(5,int(d['value'])))
    elif action=='wishlist':
        app=safe_id(d['id']);state['wishlist']=list(set(state['wishlist'])^{app})
    elif action=='time':
        app=safe_id(d['id']);value=d['value']
        if value is None or value=='':state['completionTimes'].pop(app,None)
        else:
            number=float(value)
            if not math.isfinite(number) or not 0<=number<=100000:raise ValueError('Enter a valid completion time from 0 to 100,000 hours.')
            state['completionTimes'][app]=number
    elif action=='settings':
        allowed={'spoilers','launchWithSteam','launchWithWindows','startMinimized','closeToTray','exitWithSteam','autoSync','presence','trackSessions'}
        updated={**state['settings'],**{k:bool(v) for k,v in d.items() if k in allowed}}
        if 'launchWithSteam' in d or 'launchWithWindows' in d:
            if os.name!='nt':raise ValueError('Startup settings are available on Windows only.')
            startup(updated.get('launchWithSteam',False),updated.get('launchWithWindows',False))
        state['settings']=updated
    elif action=='discord-begin':
        candidate=broker('/steam/auth/begin',{}); url=urllib.parse.urlsplit(candidate['url']); q=urllib.parse.parse_qs(url.query)
        if url.scheme!='https' or url.netloc!='discord.com' or url.path!='/oauth2/authorize' or not q.get('state'):raise ValueError('Unexpected Discord authorization URL.')
        if auth_origin()==PUBLIC_CONFIG.get('origin') and PUBLIC_CONFIG.get('client_id') and (q.get('client_id')!=[PUBLIC_CONFIG['client_id']] or q.get('redirect_uri')!=[PUBLIC_CONFIG['callback']]):raise ValueError('Unexpected Formline Discord application.')
        pending=candidate;webbrowser.open(pending['url']);return {'ok':True}
    elif action=='discord-poll':
        if not pending:raise ValueError('Start Discord sign-in first.')
        result=broker('/steam/auth/poll',{'pair':pending['pair'],'key':pending['key']})
        if result.get('status')=='connected':
            if not result.get('session') or not isinstance(result.get('user'),dict):raise ValueError('Invalid sign-in response.')
            state['discord']=result['user'];credentials['community']=result['session'];pending=None;save()
        elif result.get('status') in ('expired','failed','cancelled'):pending=None
        return {k:v for k,v in result.items() if k!='session'}
    elif action=='discord-disconnect':
        if credentials['community']:
            try:broker('/steam/community/revoke',{'session':credentials['community']})
            except (OSError,ValueError):pass
        credentials['community']='';state['discord']=None;pending=None
    elif action=='community-list':return broker('/steam/community/plugins',{})
    elif action=='community-publish':return broker('/steam/community/publish',{'session':credentials['community'],'manifest':community.manifest(d['manifest'])})
    elif action=='share-create':
        stats={'games':len(state['games']),'hours':round(sum(g.get('minutes') or 0 for g in state['games'])/60),'completed':sum(bool(a) and all(x['unlocked'] for x in a) for a in state['achievements'].values()),'achievements':sum(x['unlocked'] for a in state['achievements'].values() for x in a)}
        result=broker('/steam/community/share',{'session':credentials['community'],'stats':stats});state['shareLinks'].append(result);save();return result
    elif action=='share-delete':
        broker('/steam/community/delete-share',{'session':credentials['community'],'id':d['id']});state['shareLinks']=[x for x in state['shareLinks'] if x['id']!=d['id']]

    elif action=='plugin':
        p=d.get('manifest',{});name=str(p.get('name','')).strip();pid=str(p.get('id',''))
        if not re.fullmatch(r'[a-z0-9][a-z0-9.-]{1,63}',pid) or not name or len(name)>80:raise ValueError('Invalid plugin ID/name.')
        filt=p.get('filter',{})
        if not isinstance(filt,dict) or set(filt)-{'installed','minHours','maxHours'}:raise ValueError('Unsupported plugin filter.')
        for k,v in filt.items():
            if k=='installed' and not isinstance(v,bool):raise ValueError('installed must be boolean.')
            if k!='installed' and (not isinstance(v,(float,int)) or v<0):raise ValueError('Hours must be nonnegative.')
        state['plugins']=[x for x in state['plugins'] if x['id']!=pid]+[{'id':pid,'name':name,'filter':filt}]
    elif action=='plugin-remove':state['plugins']=[x for x in state['plugins'] if x['id']!=d.get('id')]
    else:raise ValueError('Unknown action')
    save();return view_state()

def startup(with_steam,with_windows):
    if os.name!='nt':return
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER,r'Software\Microsoft\Windows\CurrentVersion\Run') as k:
        if with_steam or with_windows:
            cmd=subprocess.list2cmdline([sys.executable]+([] if getattr(sys,'frozen',False) else [str(Path(__file__).resolve())])+(['--watch-steam'] if with_steam and not with_windows else []))
            winreg.SetValueEx(k,'KyroHub',0,winreg.REG_SZ,cmd)
        else:
            try:winreg.DeleteValue(k,'KyroHub')
            except FileNotFoundError:pass

def steam_running():
    if os.name=='nt':
        return 'steam.exe' in subprocess.run(['tasklist','/FI','IMAGENAME eq steam.exe'],capture_output=True,text=True,creationflags=0x08000000).stdout.lower()
    return False

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def response(self,status,body,ctype='application/json'):
        raw=json.dumps(body).encode() if ctype=='application/json' else body
        self.send_response(status);self.send_header('Content-Type',ctype);self.send_header('Content-Length',str(len(raw)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(raw)
    def allowed(self):return self.headers.get('Host')==f'127.0.0.1:{self.server.server_port}'
    def do_GET(self):
        if not self.allowed():return self.response(403,{'error':'Local only'})
        p=urllib.parse.urlsplit(self.path).path
        if p=='/':return self.response(200,(ROOT/'index.html').read_text(encoding='utf-8').replace('__SESSION_TOKEN__',token).encode(),'text/html; charset=utf-8')
        if re.fullmatch(r'/cover/\d{1,12}',p):
            if self.headers.get('Sec-Fetch-Site')=='cross-site':return self.response(403,{'error':'Local only'})
            aid=p.rsplit('/',1)[1];result=None
            try:
                custom=ext.art_list(credentials['sid'],aid).get('cover')
                if custom:
                    file=ext.grid_dir(credentials['sid'])/custom
                    if file.is_file() and not file.is_symlink() and file.stat().st_size<=8_000_000:
                        data=file.read_bytes()
                        if data.startswith(b'\xff\xd8\xff'):result=(data,'image/jpeg')
                        elif data.startswith(b'\x89PNG\r\n\x1a\n'):result=(data,'image/png')
            except (OSError,ValueError,KeyError,TypeError):pass
            result=result or steam.cached_cover(aid);
            if result:return self.response(200,*result)
            return self.response(404,{'error':'No cached cover'})
        if p in ['/formline.css','/steam.css','/app.js','/extra.js','/formline.svg']:
            return self.response(200,(ROOT/p[1:]).read_bytes(),{'css':'text/css','js':'text/javascript','svg':'image/svg+xml'}[p.rsplit('.',1)[1]])
        return self.response(404,{'error':'Not found'})
    def do_POST(self):
        if not self.allowed() or self.headers.get('X-Formline-Session')!=token or self.headers.get('Origin') not in (None,f'http://127.0.0.1:{self.server.server_port}'):
            return self.response(403,{'error':'Invalid local session'})
        try:
            n=int(self.headers.get('Content-Length','0'))
            if n<0 or n>12_000_000:raise ValueError('Invalid payload size')
            d=json.loads(self.rfile.read(n) or b'{}');
            if not isinstance(d,dict):raise ValueError('Expected a JSON object.')
            action=self.path.removeprefix('/api/')
            if action in ('heartbeat','close'):
                desktop.heartbeat(action=='close')
                return self.response(200,{'ok':True})
            if action=='state':
                with lock:raw=json.dumps(view_state(),separators=(',',':')).encode()
                return self.response(200,raw,'application/json; charset=utf-8')
            if action in ('achievements','achievement-write'):out=achievement_request(action,d)
            elif action in ('free-dlc','metadata'):out=handle(action,d)
            else:
                with lock:out=view_state() if action=='state' else handle(action,d)
            self.response(200,out)
        except (ValueError,KeyError,TypeError, OSError,urllib.error.URLError) as e:
            self.response(400,{'error':str(e) if not isinstance(e,urllib.error.URLError) else 'Remote service unavailable or rejected the request. Check the connection and try again.'})
        except Exception:
            logging.error('Request failed for action %s', self.path.split('?')[0])
            self.response(500,{'error':'Something went wrong. Your request could not be completed.'})

def presence_watch():
    rpc=None;current=None;last=None
    while True:
        try:
            cfg=state.get('presenceConfig',{});cid=cfg.get('clientId') or os.getenv('FORMLINE_DISCORD_APPLICATION_ID') or PUBLIC_CONFIG.get('client_id','');active=state.get('activeSession')
            if state['settings'].get('presence') and active and cid:
                from pypresence import Presence
                if current!=cid or rpc is None:
                    if rpc:rpc.close()
                    rpc=Presence(cid);rpc.connect();current=cid;last=None
                g=next((g for g in state['games'] if g['id']==active['app']),None);a=state['achievements'].get(active['app'],[])
                values={'details':('Playing '+(g['name'] if g else 'a Steam game'))[:128] if cfg.get('showGame') else 'Playing on Steam'}
                if cfg.get('showProgress') and a:values['state']=f"{sum(x['unlocked'] for x in a)} / {len(a)} achievements"
                if cfg.get('showElapsed'):values['start']=active['start']
                if last!=values:rpc.update(**values);last=values
            elif rpc:
                rpc.clear();rpc.close();rpc=None;current=None;last=None
        except Exception:
            if rpc:
                try:rpc.close()
                except Exception:pass
            rpc=None;current=None;last=None
        time.sleep(15)

def session_watch():
    while True:
        try:
            active=ext.active_game() if state['settings'].get('trackSessions') or state['settings'].get('presence') else None
            with lock:
                old=state.get('activeSession');now=int(time.time())
                if (old or {}).get('app')!=active:
                    if state['settings'].get('trackSessions'):ext.finish_session(state['sessions'],old,now)
                    state['activeSession']={'app':active,'start':now} if active else None;save()
        except (OSError,ValueError,KeyError,TypeError):pass
        time.sleep(10)

wake=threading.Event(); resync=threading.Event(); priorities=[]

def merge_public(remote,sid):
    if credentials['sid']!=sid:return
    if not remote and any(g.get('owned') for g in state['games']):
        state['publicSync']='limited'
        return
    old={g['id']:g for g in state['games']}
    merged={g['id']:{**g,'owned':True} for g in remote}
    for aid,g in old.items():
        if aid not in merged:
            if g.get('installed') or g.get('cached'):merged[aid]={**g,'owned':None}
            continue
        r=merged[aid]
        merged[aid]={**g,**r,'installed':bool(g.get('installed')),'minutes':r.get('minutes') if r.get('minutes') is not None else g.get('minutes'),'last':max(r.get('last') or 0,g.get('last') or 0)}
    state['games']=list(merged.values());state['publicSync']='synced';state['onlineSteamId']=sid;state['lastOnlineSync']=int(time.time());save()

def library_worker():
    while True:
        try:
            if state['settings'].get('autoSync',True) or resync.is_set():
                resync.clear()
                with lock:sync(False);sid=credentials['sid'];key=credentials['key']
                if sid:
                    try:
                        remote=steam.owned(key,sid) if key else automation.public_library(sid)
                        with lock:merge_public(remote,sid)
                    except Exception:
                        with lock:
                            if credentials['sid']==sid:state['publicSync']='limited';save()
        except Exception:logging.exception('Library refresh failed')
        resync.wait(600)

def enrich_game(aid,name,kind):
    if kind=='review':return automation.reviews(aid)
    if kind=='store':return ext.store(aid)
    if kind=='rarity':return {'rarity':automation.global_rarity(aid)}
    times=automation.times(aid,name)
    return {'times':times} if times else {}

def metadata_worker(kind):
    attempts={}; stamp={'review':'reviewUpdated','store':'storeUpdated','time':'timeUpdated','rarity':'rarityUpdated'}[kind]
    while True:
        try:
            if not state['settings'].get('autoSync',True):time.sleep(3);continue
            if kind=='time' and desktop.status.get('howlongtobeatpy')!='ready':time.sleep(3);continue
            now=time.time()
            with lock:
                rank={a:i for i,a in enumerate(priorities)}
                order=sorted(state['games'],key=lambda g:(rank.get(g['id'],len(rank)),-(g.get('last') or 0)))
                g=next((g.copy() for g in order if (kind!='rarity' or state['achievements'].get(g['id'])) and now-attempts.get(g['id'],0)>180 and now-state['metadata'].get(g['id'],{}).get(stamp,0)>86400),None)
                if g:attempts[g['id']]=now
            if not g:wake.wait(2);wake.clear();continue
            aid=g['id']
            try:
                result=enrich_game(aid,g['name'],kind)
                if result:
                    with lock:
                        m=state['metadata'].setdefault(aid,{})
                        if kind=='review' and result.get('rating') is None and m.get('rating') is not None:
                            result={'reviewChecked':int(time.time())}
                        if kind=='rarity':
                            for a in state['achievements'].get(aid,[]):
                                if a['id'] in result['rarity']:a['rarity']=result['rarity'][a['id']]
                        else:m.update({k:v for k,v in result.items() if v is not None})
                        m[stamp]=int(time.time())
                        if m.get('times',{}).get('completionist') is not None:state['completionTimes'][aid]=m['times']['completionist']
                        save()
            except urllib.error.HTTPError as e:
                if e.code==429:time.sleep(45)
            except Exception:pass
            time.sleep(1.5 if kind=='review' else 2)
        except Exception:logging.exception('Metadata refresh failed');time.sleep(5)

def automatic_worker():
    threading.Thread(target=library_worker,daemon=True).start()
    for kind in ('review','store','time','rarity'):threading.Thread(target=metadata_worker,args=(kind,),daemon=True).start()

def main():
    if '--watch-steam' in sys.argv:
        if os.name!='nt':return
        import ctypes
        watcher=ctypes.WinDLL('kernel32',use_last_error=True)
        watcher.CreateMutexW.restype=ctypes.c_void_p
        watch_mutex=watcher.CreateMutexW(None,False,'Local\\KyroHubWatcher')
        if not watch_mutex or ctypes.get_last_error()==183:return
        while not steam_running():time.sleep(5)
    if os.name=='nt':
        import ctypes
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.CreateMutexW.restype=ctypes.c_void_p
        mutex=kernel.CreateMutexW(None,False,'Local\\KyroHubDesktop')
        if not mutex or ctypes.get_last_error()==183:return
    if state.get('activeSession'):state['activeSession']=None;save()
    if not state['settings'].get('autoSync',True):
        try:sync()
        except Exception:logging.exception('Local scan failed')
    if os.name=='nt' and (state['settings'].get('launchWithWindows') or state['settings'].get('launchWithSteam')):
        try:startup(state['settings'].get('launchWithSteam'),state['settings'].get('launchWithWindows'))
        except OSError:logging.exception('Startup shortcut unavailable')
    if state['settings'].get('autoSync',True):
        threading.Thread(target=desktop.install,args=(HOME,),daemon=True).start()
    threading.Thread(target=automatic_worker,daemon=True).start();threading.Thread(target=session_watch,daemon=True).start();threading.Thread(target=presence_watch,daemon=True).start(); server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{server.server_port}/'
    try:
        if '--browser' in sys.argv:webbrowser.open(url);threading.Event().wait()
        else:desktop.window(url,HOME,bool(state['settings'].get('startMinimized')))
    finally:
        server.shutdown()
        with lock:
            if state.get('activeSession') and state['settings'].get('trackSessions'):
                ext.finish_session(state['sessions'],state['activeSession'],int(time.time()))
            state['activeSession']=None
            save()
if __name__=='__main__':
    if sys.argv[1:]==['--self-test']:
        if getattr(sys,'frozen',False):import webview
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        for asset in ('','app.js','extra.js','steam.css','formline.css','formline.svg'):
            with urllib.request.urlopen(f'http://127.0.0.1:{server.server_port}/'+asset,timeout=5) as r:
                content=r.read().decode('utf-8')
                assert content and (asset or token in content)
        server.shutdown()
        (HOME/'passed').touch()
    elif len(sys.argv)==4 and sys.argv[1]=='--achievement-worker':native_achievements.worker(sys.argv[2],sys.argv[3])
    else:main()
