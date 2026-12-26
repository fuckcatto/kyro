import json, os, re, time, urllib.request, urllib.parse
from pathlib import Path
import local_library

def vdf(text):
    tokens=re.findall(r'"((?:\\.|[^"\\])*)"|([{}])',re.sub(r'(?m)^\s*//.*$','',text)); i=0
    def parse():
        nonlocal i
        out={}
        while i<len(tokens):
            key,brace=tokens[i]; i+=1
            if brace=='}':break
            if brace:raise ValueError('Unexpected brace')
            if i==len(tokens):raise ValueError('Missing VDF value')
            val,b=tokens[i];i+=1
            out[key.replace('\\\\','\\')]=parse() if b=='{' else val.replace('\\\\','\\').replace('\\"','"')
        return out
    return parse()

def read(path):
    try:return vdf(path.read_text(encoding='utf-8-sig',errors='replace'))
    except (OSError,ValueError):return {}

def root():
    candidates=[]
    if os.getenv('FORMline_STEAM_PATH'):candidates.append(Path(os.environ['FORMline_STEAM_PATH']))
    if os.name=='nt':
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Valve\Steam') as k:candidates.append(Path(winreg.QueryValueEx(k,'SteamPath')[0]))
        except OSError:pass
        candidates.append(Path(os.getenv('ProgramFiles(x86)','C:/Program Files (x86)'))/'Steam')
    candidates += [Path.home()/'.steam/steam',Path.home()/'.local/share/Steam',Path.home()/'Library/Application Support/Steam']
    return next((p for p in candidates if (p/'steamapps').is_dir()),None)

def nonnegative_int(v):
    try:return max(0,int(v))
    except (ValueError,TypeError,OverflowError):return 0

def scan(base=None):
    base=base or root()
    if not base:return {'path':None,'steamid':None,'games':[],'accounts':[]}
    libs={base}; folders=read(base/'steamapps/libraryfolders.vdf').get('libraryfolders',{})
    for k,x in (folders.items() if isinstance(folders,dict) else []):
        if str(k).isdigit():
            if isinstance(x,dict) and x.get('path'):libs.add(Path(x['path']))
            elif isinstance(x,str):libs.add(Path(x))
    games={}
    for lib in libs:
        for manifest in (lib/'steamapps').glob('appmanifest_*.acf'):
            d=read(manifest).get('AppState',{}); app=d.get('appid','') if isinstance(d,dict) else ''
            if not isinstance(app,str) or not app.isdigit() or not isinstance(d.get('name'),str) or not d['name']:continue
            games[app]={'id':app,'name':d['name'],'installed':True,'size':nonnegative_int(d.get('SizeOnDisk')),'last':nonnegative_int(d.get('LastPlayed')),'minutes':None,'folder':str(lib/'steamapps/common'/str(d.get('installdir','')))}
    accounts=read(base/'config/loginusers.vdf').get('users',{}); users=[{'id':k,'name':x.get('PersonaName','Steam user'),'recent':str(next((v for k,v in x.items() if k.lower()=='mostrecent'),'0'))=='1'} for k,x in (accounts.items() if isinstance(accounts,dict) else []) if k.isdigit() and isinstance(x,dict)]
    selected=next((x for x in users if x['recent']),users[0] if len(users)==1 else None)
    # Local playtime is useful even when the account's online library is private.
    if selected:
        aid=int(selected['id'])-76561197960265728
        if 0<aid<2**32:
            local=read(base/'userdata'/str(aid)/'config/localconfig.vdf')
            def child(d,key):
                return next((v for k,v in d.items() if k.lower()==key.lower() and isinstance(v,dict)),{}) if isinstance(d,dict) else {}
            apps=local
            for key in ('UserLocalConfigStore','Software','Valve','Steam','apps'):apps=child(apps,key)
            cache=local_library.cache_ids(base)
            peruser=base/'userdata'/str(aid)/'config/librarycache'
            cached_user={p.stem for p in peruser.glob('*.json') if p.stem.isdigit()}
            known=set(games)|cache|cached_user|{k for k,v in apps.items() if k.isdigit() and isinstance(v,dict) and any(x.lower() in ('playtime','lastplayed') for x in v)}
            meta=local_library.appinfo(base,known)
            for app in known:
                info=meta.get(app,{})
                if info and str(info.get('type','')).lower()!='game':
                    games.pop(app,None);continue
                if app not in games:
                    if not isinstance(info.get('name'),str) or not info['name']:continue
                    games[app]={'id':app,'name':info['name'],'installed':False,'minutes':None,'last':0,'cached':True}
                g=games[app];a=apps.get(app,{})
                if isinstance(a,dict):
                    vals={k.lower():v for k,v in a.items()}
                    if 'playtime' in vals:g['minutes']=nonnegative_int(vals['playtime'])
                    g['last']=max(g['last'],nonnegative_int(vals.get('lastplayed')))
                if 'review_percentage' in info:
                    try:
                        r=int(info['review_percentage'])
                        if 0<=r<=100 and int(info.get('review_score',1))>0:g['cachedRating']=r
                    except (ValueError,TypeError):pass
    return {'path':str(base),'steamid':selected['id'] if selected else None,'games':list(games.values()),'accounts':users}

def request(path,params):
    url='https://api.steampowered.com/'+path+'?'+urllib.parse.urlencode(params)
    req=urllib.request.Request(url,headers={'User-Agent':'FormlineSteam/0.1'})
    with urllib.request.urlopen(req,timeout=20) as r:return json.loads(r.read(8_000_000))

def owned(key,sid):
    data=request('IPlayerService/GetOwnedGames/v1/',{'key':key,'steamid':sid,'include_appinfo':1,'include_played_free_games':1})['response']
    if 'games' not in data and data.get('game_count')!=0:raise ValueError('Steam library unavailable; verify profile visibility and API credentials.')
    return [{'id':str(g['appid']),'name':g.get('name',str(g['appid'])),'minutes':g.get('playtime_forever',0),'last':g.get('rtime_last_played',0),'installed':False} for g in data.get('games',[])]

def achievements(key,sid,app):
    raw=request('ISteamUserStats/GetPlayerAchievements/v1/',{'key':key,'steamid':sid,'appid':app,'l':'english'}).get('playerstats',{})
    if not raw.get('success'):raise ValueError('Steam did not return achievement data.')
    try: schema=request('ISteamUserStats/GetSchemaForGame/v2/',{'key':key,'appid':app,'l':'english'}).get('game',{}).get('availableGameStats',{}).get('achievements',[])
    except (OSError,ValueError):schema=[]
    try: rarity=request('ISteamUserStats/GetGlobalAchievementPercentagesForApp/v2/',{'gameid':app}).get('achievementpercentages',{}).get('achievements',[])
    except (OSError,ValueError):rarity=[]
    meta={x['name']:x for x in schema}; rates={x['name']:x['percent'] for x in rarity}
    return [{'id':x['apiname'],'name':meta.get(x['apiname'],{}).get('displayName',x.get('name',x['apiname'])),'description':meta.get(x['apiname'],{}).get('description',x.get('description','')),'hidden':bool(meta.get(x['apiname'],{}).get('hidden',0)),'unlocked':bool(x.get('achieved')),'time':x.get('unlocktime',0),'rarity':rates.get(x['apiname']),'icon':meta.get(x['apiname'],{}).get('icon','')} for x in raw.get('achievements',[])]


def cached_cover(app,base=None):
    if not re.fullmatch(r'\d{1,12}',str(app)):return None
    base=base or root()
    if not base:return None
    cache=base/'appcache/librarycache'; folder=cache/str(app)
    names=('library_header.jpg','header.jpg','library_header.png','header.png','capsule_616x353.jpg')
    paths=[]
    try: dirs=sorted((x for x in folder.iterdir() if x.is_dir() and re.fullmatch(r'[a-fA-F0-9]{40,64}',x.name)),key=lambda x:x.stat().st_mtime,reverse=True)
    except OSError:dirs=[]
    for name in names:
        paths.extend([folder/name,cache/(str(app)+'_'+name),*(d/name for d in dirs)])
    for path in paths:
        try:
            if path.is_symlink() or not path.resolve().is_relative_to(cache.resolve()) or path.stat().st_size>8_000_000:continue
            data=path.read_bytes()
            if data.startswith(b'\xff\xd8\xff'):return data,'image/jpeg'
            if data.startswith(b'\x89PNG\r\n\x1a\n'):return data,'image/png'
        except OSError:continue
    return None
