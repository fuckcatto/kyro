"""Read-only online enrichment. All providers are optional and failures stay unknown."""
import json, re, time, math, urllib.error, xml.etree.ElementTree as ET
from urllib.parse import urlencode
import extensions as ext

def public_library(sid):
    if not re.fullmatch(r'\d{17}',str(sid)):raise ValueError('Invalid Steam account')
    raw=ext.get('https://steamcommunity.com/profiles/'+sid+'/games/?xml=1',limit=8_000_000)
    if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():raise ValueError('Unsupported response')
    doc=ET.fromstring(raw)
    games=doc.find('games')
    if games is None:raise ValueError('Public library unavailable')
    out=[]
    for g in games.findall('game'):
        app=g.findtext('appID','');name=g.findtext('name','');hrs=g.findtext('hoursOnRecord')
        if not app.isdigit() or not name:continue
        try:minutes=round(float(hrs.replace(',',''))*60) if hrs is not None else None
        except (ValueError,OverflowError):minutes=None
        out.append({'id':app,'name':name,'minutes':minutes,'last':0,'installed':False,'owned':True})
    return out

def reviews(app):
    params={'appid':int(app),'languages':['all'],'filter':1,'review_type':0,'purchase_type':1,'num_per_page':1}
    try:
        raw=json.loads(ext.get('https://api.steampowered.com/IUserReviewsService/GetAppReviews/v1/?'+urlencode({'input_json':json.dumps(params)})))
        q=(raw.get('response') or raw).get('query_summary',{})
        if 'total_positive' not in q or 'total_negative' not in q:raise ValueError('Review summary unavailable')
    except (OSError,ValueError,TypeError,AttributeError):
        raw=json.loads(ext.get('https://store.steampowered.com/appreviews/'+str(int(app))+'?'+urlencode({'json':1,'filter':'all','language':'all','purchase_type':'steam','num_per_page':1})))
        q=raw.get('query_summary',{})
        if 'total_positive' not in q or 'total_negative' not in q:raise ValueError('Review summary unavailable')
    pos=int(q['total_positive']);neg=int(q['total_negative'])
    if min(pos,neg)<0:raise ValueError('Invalid review totals')
    return {'rating':round(100*pos/(pos+neg)) if pos+neg else None,'reviewCount':pos+neg,'ratingSource':'Steam','reviewLabel':q.get('review_score_desc','')}

def global_rarity(app):
    if not re.fullmatch(r'\d{1,12}',str(app)):raise ValueError('Invalid App ID')
    raw=json.loads(ext.get('https://api.steampowered.com/ISteamUserStats/GetGlobalAchievementPercentagesForApp/v2/?'+urlencode({'gameid':app})))
    rows=raw.get('achievementpercentages',{}).get('achievements',[])
    return {r['name']:float(r['percent']) for r in rows if isinstance(r,dict) and isinstance(r.get('name'),str) and isinstance(r.get('percent'),(int,float)) and 0<=r['percent']<=100}

def normalize(s):return ''.join(c for c in str(s).casefold() if c.isalnum())
def match_times(entries,app,name):
    exact=[];title=[]
    for e in entries or []:
        j=getattr(e,'json_content',None) or {}; ident=j.get('profile_steam') or j.get('steam_app_id')
        if str(ident)==str(app):exact.append(e)
        elif not ident and normalize(getattr(e,'game_name',''))==normalize(name):title.append(e)
    candidates=exact or title
    if len(candidates)!=1:return {}
    e=candidates[0];out={}
    for key,attr in [('main','main_story'),('extra','main_extra'),('completionist','completionist')]:
        value=getattr(e,attr,None)
        if isinstance(value,(float,int)) and math.isfinite(value) and value>0:out[key]=round(value,1)
    if out:out.update(source='HowLongToBeat',match='Steam App ID' if exact else 'Exact title')
    return out

def times(app,name):
    from howlongtobeatpy import HowLongToBeat
    return match_times(HowLongToBeat().search(name),app,name)
