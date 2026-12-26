"""Steam integrations. Network requests are limited to explicitly supported services."""
import base64, io, json, os, re, time, urllib.request, urllib.parse, subprocess, shutil
from pathlib import Path
import steam

def get(url,headers=None,limit=8_000_000):
    req=urllib.request.Request(url,headers={'User-Agent':'FormlineSteam/0.2',**(headers or {})})
    with urllib.request.urlopen(req,timeout=12) as r:
        data=r.read(limit+1)
        if len(data)>limit:raise ValueError('Response too large')
        return data

def store(app):
    raw=json.loads(get('https://store.steampowered.com/api/appdetails?'+urllib.parse.urlencode({'appids':app,'cc':'us','l':'english'}))).get(app,{})
    if not raw.get('success'):raise ValueError('Store metadata unavailable.')
    d=raw['data']; price=d.get('price_overview',{})
    return {'genres':[x['description'] for x in d.get('genres',[])], 'developers':d.get('developers',[]),'dlc':[str(x) for x in d.get('dlc',[]) if str(x).isdigit()],'free':bool(d.get('is_free')),'price':0 if d.get('is_free') else price.get('final'),'currency':price.get('currency','USD'),'metacritic':d.get('metacritic',{}).get('score'),'headerImage':d.get('header_image',''),'name':d.get('name',''),'type':d.get('type',''),'updated':int(time.time())}

def grid_dir(sid):
    base=steam.root()
    if not base or not sid or not re.fullmatch(r'\d{17}',sid):raise ValueError('Select your local Steam account first.')
    aid=int(sid)-76561197960265728
    if not 0<aid<2**32:raise ValueError('Invalid local Steam account.')
    path=base/'userdata'/str(aid)/'config/grid'
    if not path.parent.is_dir():raise ValueError('Local account configuration not found.')
    return path
SUFFIX={'portrait':'p','cover':'','hero':'_hero','logo':'_logo','icon':'_icon'}
def art_list(sid,app):
    path=grid_dir(sid);out={}
    for k,s in SUFFIX.items():
        for ext in ['png','jpg','jpeg','webp','ico']:
            f=path/(app+s+'.'+ext)
            if f.is_file():out[k]=f.name;break
    return out

def art_write(sid,app,kind,data,backup):
    from PIL import Image
    if kind not in SUFFIX:raise ValueError('Unknown artwork type.')
    if len(data)>8_000_000:raise ValueError('Image too large (8 MB max).')
    with Image.open(io.BytesIO(data)) as im:
        if im.width*im.height>25_000_000:raise ValueError('Image dimensions too large.')
        im.load(); out=io.BytesIO();im.convert('RGBA').save(out,'PNG')
    path=grid_dir(sid);path.mkdir(exist_ok=True); backup.mkdir(parents=True,exist_ok=True)
    for ext in ['png','jpg','jpeg','webp','ico']:
        f=path/(app+SUFFIX[kind]+'.'+ext)
        if f.is_file():shutil.copy2(f,backup/(str(time.time_ns())+'-'+f.name))
    target=path/(app+SUFFIX[kind]+'.png');tmp=target.with_suffix('.tmp');tmp.write_bytes(out.getvalue());tmp.replace(target)
    for suffix in ['jpg','jpeg','webp','ico']:
        f=path/(app+SUFFIX[kind]+'.'+suffix)
        if f.is_file():f.unlink()
    return art_list(sid,app)

def sgdb(app,kind,key):
    typ={'portrait':'grids','cover':'grids','hero':'heroes','logo':'logos','icon':'icons'}.get(kind)
    if not typ or not key:raise ValueError('Enter a SteamGridDB API key first.')
    params={'nsfw':'false','humor':'false','limit':20}
    if kind=='portrait':params['dimensions']='600x900'
    if kind=='cover':params['dimensions']='460x215,920x430'
    url='https://www.steamgriddb.com/api/v2/'+typ+'/steam/'+app+'?'+urllib.parse.urlencode(params)
    raw=json.loads(get(url,{'Authorization':'Bearer '+key}));return [{'url':x['url'],'thumb':x.get('thumb',x['url']),'author':x.get('author',{}).get('name','')} for x in raw.get('data',[]) if valid_art_url(x.get('url','')) and valid_art_url(x.get('thumb',x.get('url','')))]
def valid_art_url(url):
    p=urllib.parse.urlsplit(url);return p.scheme=='https' and p.hostname in ('cdn.steamgriddb.com','www.steamgriddb.com') and not p.username and not p.password

def active_game():
    if os.name!='nt':return None
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Valve\Steam\ActiveProcess') as k:
            app=int(winreg.QueryValueEx(k,'RunningAppID')[0]);return str(app) if app>0 else None
    except (OSError,ValueError):return None

def finish_session(sessions,active,now):
    if active and now-active['start']>=30:
        sessions.append({**active,'end':now});del sessions[:-10000]


def free_dlc(ids):
    from concurrent.futures import ThreadPoolExecutor
    def lookup(a):
        if not re.fullmatch(r'\d{1,12}',str(a)):return None
        try:
            d=store(str(a));return {'id':str(a),'name':d['name']} if d['type']=='dlc' and d['free'] else None
        except (OSError,ValueError,KeyError,TypeError):return None
    with ThreadPoolExecutor(max_workers=4) as pool:return [d for d in pool.map(lookup,ids[:30]) if d]
