"""Frozen allocations and one-attempt fixed evaluation, separated from the policy modules."""
import math8 as me
from bench8 import *
import restore1,siteeb
from contextlib import ExitStack
from time import perf_counter_ns
PLAN='797d282ab3cffbd22ab49f3197267865f590c3d9debdb80e2b0fd7b210c301c8'
def original():
    assert digest(OUT/'plan.json')==PLAN
    r=get('plan.json')
    assert r['registry']==REG and r['manifest']==PIN
    return r
def locked(strict=True):
    verify()
    f=get('freeze.json')
    assert f['plan']==PLAN and f['asset']==me.inputs()
    assert f['sha']==digest(binary(f['tag'])) and f['relay']==digest(binary('relay2'))
    if strict:assert all(digest(HERE/k)==v for k,v in f['files'].items())
    assert f['config']==digest(ROOT/'configs/rep-outer-official.json')
    return f
def assignment(f):
    # Access to either blind role starts only after policy freeze.
    p=original()
    assert f==locked()and f['eb']==p['eb']==64
    bundle=restore1.load_locked(PIN)
    m,reg,_=bundle
    assert digest(PANEL/'manifest.json')==PIN
    pool=cohort('fixed',p['fixed_worlds'])
    src=get('p2/fixed/block-0-512.json')
    assert src['n']==512 and src['group']=='fixed'and digest(OUT/'p2/fixed/block-0-512.json')==f['collection']
    idx=registry('fixed')
    assert all(digest(OUT/f'p2/fixed/{i:04}.gz')==h for i,h in enumerate(src['files']))
    sets={c:[]for c in CELLS};avail={}
    for c,n in p['quota'].items():
        avail[c]=len(pool[c])
        for rank,(i,j)in enumerate(pool[c][:n],1):
            sets[c].append(dict(cell=c,rank=rank,sort=rank,id=f'{c}-{rank:03}',i=i,j=j,
                source='fixed',donor=sha(idx[i]['master'].encode())[:16]))
    plate=sorted(m['rows'],key=lambda r:(r['rank'],r['slot']))
    assert len(plate)==768 and all(r['rank']<=64 for r in plate)
    for r in plate:
        c='1'+r['room'];assert c in ('1Boss','1Elite')
        sets[c].append(dict(cell=c,rank=r['rank'],sort=len(sets[c])+1,id=r['slot'],source='eb',public=r['public'],enc=r['enc'],donor=r['donor']))
        avail[c]=len(sets[c])
    items=sorted([z for v in sets.values()for z in v],key=lambda w:(w['sort'],CELLS.index(w['cell'])))
    assert len(set(x['id']for x in items))==len(items)
    for i,item in enumerate(items):
        c=item['cell']
        arms=f['cells'][c]['arms']
        offset=(item['sort']-1+CELLS.index(c))%len(arms)
        play=arms[offset:]+arms[:offset]
        if ((item['sort']-1)//len(play))%2:play=play[::-1]
        item.update(slot=i,play=play)
    denom={c:len(sets[c])for c in CELLS}
    v=dict(pin=digest(OUT/'freeze.json'),manifest=PIN,available=avail,items=items,denom=denom,at=now())
    info('fixed allocation',len(items),denom,avail,save('allocation.json',v))
def entries():
    v=get('allocation.json')
    assert v['pin']==digest(OUT/'freeze.json')and v['manifest']==PIN and v['denom']==Counter(r['cell']for r in v['items'])
    return v['items']
def restoration(v,bundle,item):
    if item['source']=='eb':
        r=restore1.trusted_entry(bundle,item['id'])
        assert r['public']==item['public'] and r['prefix']['enc']==item['enc']
    else:
        r=from_p2(v.probe,item['source'],[item['i'],item['j']])
    b=r['prefix']
    assert str(b['act'])+b['room']==item['cell']and r['donor']==item['donor']
    assert (restore1.frame_hash(r['frame'])if item['source']=='eb'else g.sha(g.raw(r['frame'])))==r['public']
    assert b['prefix']and r['frame']['board']['hp']==b['entry']
    return r
def arm_file(item,a):return f"fixed/{a}/{item['id']}.gz"
def mark(item,a):return f"issued/{a}/{item['id']}.json"
class Engines:
    def __init__(self,tag):
        self.stack=ExitStack()
        self.v=self.stack.enter_context(closing(Verify()))
        self.host=self.stack.enter_context(closing(Host(tag)))
        self.me=self.stack.enter_context(closing(me.E58()))
    def close(self):self.stack.close()
    def call(self,r,a,cfg):
        return one(self.v,self.host,self.me,r,a,cfg)
    def warm(self,f):
        # All starts, including any recovery, use only development preambles.
        p=f['warm'];r=from_p2(self.v.probe,'dev',p)
        c='1Normal'
        assert r['prefix']['room']=='Normal'and r['prefix']['act']==1
        for arm in f['cells'][c]['arms']:
            z=self.call(r,arm,f['cells'][c]['config'][arm])
            assert 'gap'not in z and z['tape']
def physical(item,r,arm,result):
    if 'gap'not in result:
        assert result['whole']>0 and result['settled']>=0 and result['won']==(result['settled']>0)
        assert result['paid']==sum(result['fees']) and result['tape']and len(result['tape'])==len(result['fees'])
        assert result['proof']and result['projection']
        if item['source']!='eb':assert result['projection'][0]==r['public']
        status='FULL'
    else:status=result['gap']
    return dict(slot=item['slot'],id=item['id'],arm=arm,donor=item['donor'],cell=item['cell'],at=now(),
                status=status,public=r['public'],enc=r['prefix']['enc'],start_hp=r['prefix']['entry'],result=result)
def fixed(start=0,stop=100000,reserve=4300):
    f=locked();items=entries();bundle=restore1.load_locked(PIN)
    assert 0<=start<len(items)and start<stop and reserve>=3750
    eng=None
    nr=Counter();times=Counter();t0=time.time()
    try:
        for k,item in enumerate(items[start:stop],start):
            if remain()<reserve:info('reserve',k,remain());break
            guard()
            if all((OUT/arm_file(item,a)).exists()for a in item['play']):continue
            assert k==item['slot']
            r=None
            for a in item['play']:
                p=arm_file(item,a)
                if (OUT/p).exists():continue
                if (OUT/mark(item,a)).exists():
                    save(p,dict(slot=k,id=item['id'],arm=a,status='interrupted',donor=item['donor'],cell=item['cell'],at=now()))
                    continue
                if eng is None:
                    eng=Engines(f['tag']);eng.warm(f)
                save(mark(item,a),dict(at=now(),slot=k,id=item['id'],arm=a,lock=digest(OUT/'freeze.json')))
                try:
                    if r is None:r=restoration(eng.v,bundle,item)
                    z=eng.call(r,a,f['cells'][item['cell']]['config'][a])
                    blob=physical(item,r,a,z)
                    nr[a,blob['status']]+=1;times[a]+=z.get('whole',0)
                    if blob['status']!='FULL':info('gap',k,a,blob['status'])
                except Exception:
                    blob=dict(slot=k,id=item['id'],arm=a,status='unverified',donor=item['donor'],cell=item['cell'],at=now(),error=traceback.format_exc())
                    nr[a,'unverified']+=1
                    save(p,orjson.dumps(blob))
                    info('unverified',k,a,blob['error'][-220:])
                    raise
                save(p,orjson.dumps(blob))
            if k%64==63 or k+1==len(items):info('fixed',k+1,'seconds',int(time.time()-t0),nr)
    finally:
        if eng is not None:eng.close()
    save(f'batches/fixed-{time.time_ns()}.json',dict(at=now(),start=start,stop=stop,times=times,counts=[[a,b,n]for (a,b),n in nr.items()]))
if __name__=='__main__':
    if sys.argv[1]=='allocate':assignment(locked())
    elif sys.argv[1]=='run':fixed(*map(int,sys.argv[2:]))
    else:raise ValueError('stage')
