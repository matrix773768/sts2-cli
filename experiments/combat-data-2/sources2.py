"""Fresh/P0/train intake only. No P0 outcomes in the sample or the frozen controller."""
from contract2 import *
from functools import lru_cache
from itertools import zip_longest
ZONES=('hand','play','discard','exhaust','top','bottom')
@lru_cache(None)
def catalog():
    assert digest(P/'catalog/release.json')=='796f8cd337c56e53343c38c6918b6acfd4965ee8198e2fa555970f64dd12bd9a'
    return read(P/'catalog/release.json')['shards']
def parent(i):
    ref=catalog()[i];s=load(ref)
    assert s['kind']=='fresh' and s['extra']['plan']['sha256']==digest(P/'design/fresh.json')
    return load(s['index'])['fights'],load(s['public']),load(s['extra']['bundle']),ref
def source(x,ix,pub,bundle,ref):
    s=x['seed'];o=x['ordinal']
    meta=ix[o];v=pub['fights'][o];cards=pub['cards']
    assert meta['seed']==s and meta['act']==2 and meta['policy']=='P0' and meta['partition']=='train'
    rooms=('Normal','Weak')if x['src']=='fresh-ordinary'else ('Elite','Boss')
    assert x['cell']=='2'+meta['room'] and meta['room']in rooms
    tape=bundle[meta['receipt']];start=meta['entry_step']
    assert tape['seed']==s and tape['verification']=='FULL' and start>0
    b=dict(v['opening'])
    for k in ZONES:b[k]=[cards[j]for j in b[k]]
    b['bag']=[[cards[j],n]for j,n in b['bag']]
    pub0=dict(v['permanent'],deck=[cards[j]for j in v['permanent']['deck']])
    assert b['hp']==meta['entry'] and pub0['floor']==meta['floor'] and pub0['ascension']==10
    pref=tape['tape'][:start];assert len(pref)==start
    opening=sig([pub0,b,v['before']])
    return dict(**x,start=start,room=meta['room'],floor=meta['floor'],enc=meta['enc'],prefix=pref,
        entry=b['hp'],opening=opening,receipt=meta['receipt'],master=ref['sha256'],
        occurrence=sig([s,start]),public=pub0,before=v['before'])
def board(t):
    boss=t.get('boss',2 if t['cell']=='2Boss' else 0)
    return dict(seed=t['seed'],act=int(t['cell'][0]),room=t['room'],floor=t['floor'],boss=boss,
        enc=t['enc'],public=t['public'],entry=t['entry'],prefix=t['prefix'],
        hash=sig([t['seed'],t['prefix']]),expected=dict(floor=t['floor'],enc=t['enc'],room=t['room'],boss=boss,before=t['before']))
def sample():
    assert digest(W/'eligible.gz')==read(W/'intake.json')['eligible']
    v=read(W/'eligible.gz');stages=defaultdict(lambda:defaultdict(list))
    for key,(donor,roots)in v['seeds'].items():
        for rank,(j,i,o,cell) in enumerate(sorted(roots,key=lambda row:sig(['d2-rank',donor,row[0]]))):
            t=dict(seed=int(key),donor=donor,ordinal=o,shard=i,id=j,cell=cell,rank=rank,src='fresh')
            stages[rank][cell].append(t)
    result=[]
    for r in sorted(stages):
        a,b=[sorted(stages[r][c],key=lambda t:sig(['d2-order',t['donor'],t['id']]))for c in ('2Elite','2Boss')]
        for pair in zip_longest(a,b):result.extend(x for x in pair if x)
    assert len({x['id']for x in result})==len(result)
    assert len({x['donor']for x in result[:len(v['seeds'])]})==len(v['seeds'])
    return result
def prep():
    guard(300_000_000)
    assert not H.exists()
    for name in ('pin.json','input.json','f5.exe'):
        p=COLD/'f8'/name
        q=L/'combat-frontier-7/run01/clean/cold7'/name
        assert digest(p)==digest(q)
        put(H/'build/f8'/name,p.read_bytes())
    assert digest(H/'build/f8/f5.exe')==read(H/'build/f8/pin.json')['sha']
    files=[ROOT/k/'closed.json' for k in ('combat-frontier-11','combat-frontier-12','combat-frontier-12.1')]
    files+=[COLD/'lab/label.exe',ROOT/'combat-frontier-12.1/build/pr4.exe',P/'catalog/release.json',P/'design/fresh.json',P/'closed.json']
    for suffix in ('frontier-7','frontier-8','frontier-9','frontier-10','frontier-11','frontier-12','frontier-12.1'):
        files.extend(sorted(E.with_name('combat-'+suffix).glob('*.py')))
    publish(W/'intake.json',dict(eligible=digest(W/'eligible.gz'),sha={str(p.relative_to(ROOT)):digest(p)for p in files},
        source='DATA1 fresh only. Whole ancestor first, fixed hash over entry id, alternate rooms within rank. Include zero-C. No outcomes or tactical filters.',
        policy='Frozen Plan at first free action through terminal. Public projection only. No change to caps, no W. Offline FULL per battle before atomic publication.',
        estimate='resident cold and warm, net eligible C per wall second includes drain and independent publication. 30min minimum close.',stamp=stamp()))
    t=sample();publish(W/'roster.gz',t)
    print('roster',len(t),Counter(x['cell']for x in t),Counter(x['rank']for x in t))
def chunk(sel):
    pool=defaultdict(list)
    for t in sel:pool[t['shard']].append(t)
    out={}
    for i,group in pool.items():
        root=parent(i)
        for t in group:out[t['id']]=source(t,*root)
    return [out[t['id']]for t in sel]
def run(cmd='pilot'):
    if cmd=='pilot':
        if not (W/'intake.json').exists():prep()
        t=read(W/'roster.gz')[:8]
        data=chunk(t);freeze(W/'demo.gz',data)
        print([(x['id'],x['start'],x['cell'],x['enc']) for x in data],stamp())
    elif cmd=='cache':cache()
    else:raise ValueError(cmd)


def cache():
    """Verify signed source shards once. Static, independently addressable training prefixes."""
    guard(650*10**6)
    ordered=read(W/'roster.gz');groups=defaultdict(list)
    for t in ordered:groups[t['shard']].append(t)
    mark=time.monotonic();entries=set();data={};files=[]
    for i,part in enumerate(sorted(groups)):
        if i%50==0:guard(450*10**6)
        src=parent(part)
        for t in groups[part]:
            v=source(t,*src);k=v['occurrence']
            assert k not in entries;entries.add(k)
            data[t['id']]=zlib.compress(raw(v),3)
        if i%250==0:print(i,len(entries),round(time.monotonic()-mark,2),stamp(),flush=True)
    assert len(data)==len(ordered)==len(entries)
    path=W/'source'
    for k in range(0,len(ordered),256):
        guard(10**7)
        blob=bytearray();idx=[]
        for row in ordered[k:k+256]:
            payload=data.pop(row['id']);idx.append([len(blob),len(payload),sha(payload)]);blob.extend(payload)
        file=path/f'{k//256}.bin'
        if not file.exists():put(file,blob)
        assert digest(file)==sha(blob)
        files.append(dict(path=file.name,sha=sha(blob),rows=idx))
    publish(W/'ready.json',dict(ready=stamp(),items=len(ordered),seconds=time.monotonic()-mark,roster=digest(W/'roster.gz'),files=files))
    print('committed source cache',len(ordered),physical(path),stamp())
class Inputs:
    def __init__(self,name='ready.json'):
        p=read(W/name)
        self.root=W/p.get('base','source');self.files=p['files'];self.n=p['items']
    def __getitem__(self,i):
        assert 0<=i<self.n
        d=self.files[i//256]
        s,n,h=d['rows'][i%256]
        with (self.root/d['path']).open('rb')as fp:fp.seek(s);x=fp.read(n)
        assert sha(x)==h
        return orjson.loads(zlib.decompress(x))
