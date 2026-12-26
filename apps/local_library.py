"""Read-only Steam app metadata; no credentials or session files accessed."""
import struct,re,functools
from pathlib import Path

@functools.lru_cache(maxsize=2)
def _appinfo(path,mtime,size,wanted):
    if size>512*1024*1024:return {}
    data=Path(path).read_bytes(); out={}; wanted=set(wanted)
    def u32(p):return struct.unpack_from('<I',data,p)[0]
    def string(p,end):
        n=data.index(0,p,end);return data[p:n].decode('utf-8','replace'),n+1
    magic=u32(0); p=8; end=len(data); table=None
    if magic==0x07564429:
        end=struct.unpack_from('<Q',data,8)[0];p=16
        if not 16<=end<len(data)-4:return {}
        count=u32(end); q=end+4;table=[]
        if count>2_000_000:return {}
        for _ in range(count):
            s,q=string(q,len(data));table.append(s)
    elif magic!=0x07564428:return {}
    def obj(p,limit,depth=0):
        if depth>32:raise ValueError('depth')
        result={}
        while p<limit:
            t=data[p];p+=1
            if t in (8,11):return result,p
            if table is None:k,p=string(p,limit)
            else:k=table[u32(p)];p+=4
            if t==0:v,p=obj(p,limit,depth+1)
            elif t==1:v,p=string(p,limit)
            elif t in (2,3,4,6):v=u32(p);p+=4
            elif t in (7,10):v=struct.unpack_from('<Q',data,p)[0];p+=8
            elif t==5:
                q=p
                while q+2<=limit and data[q:q+2]!=b'\0\0':q+=2
                if q+2>limit:raise ValueError('wide string')
                v=data[p:q].decode('utf-16le','replace');p=q+2
            else:raise ValueError('unknown value type')
            if p>limit:raise ValueError('truncated entry')
            result[k]=v
        return result,p
    while p+8<=end:
        aid=u32(p);n=u32(p+4)
        if not aid:break
        nxt=p+8+n
        if n<60 or nxt>end:break
        if aid in wanted:
            try:
                record,_=obj(p+68,nxt);common=record.get('appinfo',record).get('common',{})
                if isinstance(common,dict):out[str(aid)]=common
            except (ValueError,IndexError,struct.error,AttributeError):pass
        p=nxt
    return out

def appinfo(base,ids):
    path=base/'appcache/appinfo.vdf'
    try:
        st=path.stat();return _appinfo(str(path),st.st_mtime_ns,st.st_size,tuple(sorted(int(i) for i in ids)))
    except (OSError,ValueError,IndexError,struct.error):return {}

def cache_ids(base):
    out=set();cache=base/'appcache/librarycache'
    try:
        for p in cache.iterdir():
            m=re.fullmatch(r'(\d{1,10})(?:_.*\.(?:jpg|png))?',p.name,re.I)
            if m and (p.is_dir() or p.is_file()):out.add(m.group(1))
    except OSError:pass
    return out
