"""Deterministic stress strata, never used for population inference."""
from scope8 import *
def schedule(scan,ref,label,limit,*tags):
    preflight()
    reserve=set(read(Z/'donors.gz')['reserved'])
    root=read(Z/'schedule/early.json')['rows'][0];out=[root];pool=[]
    prev=read(Z/f'scan/{ref}.gz')['rows']
    for r,v,t in zip(read(Z/'census.gz'),read(Z/f'scan/{scan}.gz')['rows'],prev,strict=True):
        if r['hold']or not v['menu']or t['menu']or (tags and not set(tags).intersection(t['blocks'])):continue
        assert v['key']==r['id']==t['key']and r['donor']not in reserve
        pool.append(dict(key=r['id'],room=r['room'],rule=','.join(t['blocks']),rank=r['rank'],area=r['area'],donor=r['donor'],old=not r['bars']))
    covered=set()
    for _ in range(min(len(pool),int(limit))):
        item=min(pool,key=lambda e:(e['rule']in covered,e['area']in covered,sha(raw([e['key'],label]))))
        pool.remove(item);covered.update([item['area'],item['rule']]);out.append(item)
    assert len(out)>1
    save('schedule/'+label+'.json',dict(scan=scan,ref=ref,rows=out))
    print(len(out)-1,Counter(t['rule']for t in out[1:]).most_common(10))
if __name__=='__main__':schedule(*sys.argv[1:])
