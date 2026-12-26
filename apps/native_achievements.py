"""Windows x64 Steam client adapter. Runs only in an isolated helper process.
Interface ABI reference: Rick (gibbed), SteamAchievementManager (zlib license).
No Steam credentials, API keys, injected DLLs, or external executable required.
"""
import ctypes as C
import json, os, re, struct, subprocess, sys, tempfile, time
from pathlib import Path

P=C.c_void_p; I=C.c_int; U=C.c_uint32; Q=C.c_uint64; B=C.c_bool; S=C.c_char_p

class Callback(C.Structure):
    _fields_=[('user',I),('id',I),('data',P),('size',I)]

def call(ptr,index,ret,types=(),*args):
    if not ptr:raise ValueError('This Steam client interface is unavailable.')
    table=C.cast(ptr,C.POINTER(C.POINTER(P))).contents
    addr=table[index]
    if not addr:raise ValueError('Steam does not provide this operation.')
    return C.CFUNCTYPE(ret,P,*types)(addr)(ptr,*args)

class Client:
    def __init__(self,root,appid,sid):
        self.client=None;self.pipe=0;self.user=0;self.stats=None;self.appid=int(appid);self.sid=int(sid)
        if os.name!='nt' or C.sizeof(P)!=8:raise ValueError('Achievement management requires 64-bit Windows.')
        dll=Path(root)/'steamclient64.dll'
        if not dll.is_file():raise ValueError('Steam client files not found. Open Steam and try again.')
        os.environ['SteamAppId']=str(appid);os.environ['SteamGameId']=str(appid)
        self.dll=C.CDLL(str(dll.resolve()),winmode=8)
        self.dll.CreateInterface.argtypes=[S,P];self.dll.CreateInterface.restype=P
        self.dll.Steam_BGetCallback.argtypes=[I,C.POINTER(Callback),P];self.dll.Steam_BGetCallback.restype=B
        self.dll.Steam_FreeLastCallback.argtypes=[I];self.dll.Steam_FreeLastCallback.restype=B
        try:
            self.client=self.dll.CreateInterface(b'SteamClient018',None)
            self.pipe=call(self.client,0,I)
            if not self.pipe:raise ValueError('Open Steam and sign in first.')
            self.user=call(self.client,2,I,(I,),self.pipe)
            if not self.user:raise ValueError('Steam has no signed-in user.')
            utils=call(self.client,9,P,(I,S),self.pipe,b'SteamUtils005')
            if call(utils,9,U)!=self.appid:raise ValueError('Steam did not accept the selected game.')
            user=call(self.client,5,P,(I,I,S),self.user,self.pipe,b'SteamUser012')
            if not call(user,1,B):raise ValueError('Steam must be online and signed in.')
            actual=Q();call(user,2,None,(C.POINTER(Q),),C.byref(actual))
            if actual.value!=self.sid:raise ValueError('Steam account changed. Refresh your library first.')
            apps=call(self.client,15,P,(I,I,S),self.user,self.pipe,b'STEAMAPPS_INTERFACE_VERSION008')
            if not call(apps,6,B,(U,),self.appid):raise ValueError('Steam does not confirm access to this game.')
            self.stats=call(self.client,13,P,(I,I,S),self.user,self.pipe,b'STEAMUSERSTATS_INTERFACE_VERSION013')
            if not self.stats:raise ValueError('Achievement interface unavailable for this Steam client.')
        except BaseException:
            self.close();raise
    def close(self):
        if self.client and self.pipe:
            if self.user:call(self.client,4,None,(I,I),self.pipe,self.user)
            call(self.client,1,B,(I,),self.pipe)
        self.pipe=self.user=0
    def wait(self,callback,seconds=10):
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            msg=Callback();handle=Q()
            if not self.dll.Steam_BGetCallback(self.pipe,C.byref(msg),C.byref(handle)):
                time.sleep(.025);continue
            try:
                if msg.id!=callback or msg.user not in (0,self.user) or not msg.data or msg.size<12:continue
                payload=C.string_at(msg.data,min(msg.size,32));gid,result=struct.unpack_from('<Qi',payload)
                if gid & 0xFFFFFF != self.appid:continue
                if callback==1101 and not any(len(payload)>=off+8 and struct.unpack_from('<Q',payload,off)[0]==self.sid for off in (12,16)):continue
                if result!=1:raise ValueError('Steam rejected the achievement operation (result '+str(result)+').')
                return
            finally:self.dll.Steam_FreeLastCallback(self.pipe)
        raise ValueError('Steam did not confirm the request. Check that Steam is online, then refresh.')
    def refresh(self):
        if not call(self.stats,15,Q,(Q,),self.sid):raise ValueError('Steam could not request achievement data.')
        self.wait(1101)
    def list(self):
        count=call(self.stats,13,U)
        if count>100000:raise ValueError('Unexpected achievement count from Steam.')
        rows=[]
        for i in range(count):
            name=call(self.stats,14,S,(U,),i)
            if not name:raise ValueError('Steam returned an incomplete achievement list.')
            achieved=B();stamp=U()
            if not call(self.stats,8,B,(S,C.POINTER(B),C.POINTER(U)),name,C.byref(achieved),C.byref(stamp)):
                raise ValueError('Steam did not return every achievement state.')
            def attr(key):return (call(self.stats,11,S,(S,S),name,key) or b'').decode('utf-8','replace')
            ident=name.decode('utf-8');rows.append({'id':ident,'name':attr(b'name') or ident,'description':attr(b'desc'),'hidden':attr(b'hidden')=='1','unlocked':bool(achieved.value),'time':int(stamp.value),'rarity':None,'icon':''})
        return rows
    def set(self,name,target):return call(self.stats,6 if target else 7,B,(S,),name.encode('utf-8'))
    def store(self):
        if not call(self.stats,9,B):raise ValueError('Steam refused to save the changes. Refresh before retrying.')
        self.wait(1102)

def operate(client,mode,ids=None,target=None):
    client.refresh();before=client.list()
    if mode=='read':return {'achievements':before}
    if mode!='write' or type(target) is not bool:raise ValueError('Invalid achievement operation.')
    available={x['id']:x for x in before}
    if ids is None:ids=list(available)
    if not isinstance(ids,list) or not ids or any(not isinstance(x,str) or x not in available for x in ids):raise ValueError('Select valid achievements first.')
    ids=list(dict.fromkeys(ids));rejected=[];changed=[]
    for ident in ids:
        if available[ident]['unlocked']==target:continue
        if client.set(ident,target):changed.append(ident)
        else:rejected.append(ident)
    if changed:client.store();client.refresh()
    after=client.list();actual={x['id']:x['unlocked'] for x in after}
    failed=[i for i in ids if i in rejected or actual.get(i)!=target]
    return {'achievements':after,'requested':len(ids),'confirmed':len(ids)-len(failed),'failed':failed}

def worker(request_path,result_path):
    try:
        d=json.loads(Path(request_path).read_text(encoding='utf-8'))
        client=Client(d['root'],d['app'],d['sid'])
        try:r=operate(client,d['mode'],d.get('ids'),d.get('target'))
        finally:client.close()
        payload={'ok':True,'result':r}
    except Exception as e:payload={'ok':False,'error':str(e)}
    Path(result_path).write_text(json.dumps(payload),encoding='utf-8')

def invoke(root,app,sid,mode='read',ids=None,target=None):
    if os.name!='nt':raise ValueError('Live achievements are available on Windows with Steam running.')
    if not root or not sid or not re.fullmatch(r'\d{17}',str(sid)):raise ValueError('Open Steam and sign in, then refresh your library.')
    if not 0<int(app)<2**24:raise ValueError('Unsupported Steam App ID.')
    cmd=[sys.executable] if getattr(sys,'frozen',False) else [sys.executable,str(Path(__file__).with_name('app.py'))]
    with tempfile.TemporaryDirectory(prefix='FormlineAchievement-') as folder:
        req=Path(folder)/'request.json';out=Path(folder)/'result.json'
        req.write_text(json.dumps({'root':str(root),'app':str(app),'sid':str(sid),'mode':mode,'ids':ids,'target':target}),encoding='utf-8')
        try:r=subprocess.run(cmd+['--achievement-worker',str(req),str(out)],timeout=40,creationflags=0x08000000)
        except subprocess.TimeoutExpired:raise ValueError('Steam took too long to respond. Refresh before retrying.') from None
        if r.returncode or not out.is_file():raise ValueError('Steam achievement integration could not start. No change has been verified; refresh before retrying.')
        payload=json.loads(out.read_text(encoding='utf-8'))
        if not payload.get('ok'):raise ValueError(payload.get('error','Steam request failed.'))
        return payload['result']
