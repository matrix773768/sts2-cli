"""Encounter-balanced DEV subsets. One permutation of donors, then nearby entries."""
from scope8 import *
def sample(scan,label,n='2',*seen):
    preflight()
    banned={r['donor'] for sub in ('early',)+seen for r in read(Z/f'schedule/{sub}.json')['rows']}
    banned.update(read(Z/'donors.gz')['reserved'])
    root=read(Z/'schedule/early.json')['rows'][0]
    v=read(Z/'census.gz')
    by_area=defaultdict(list)
    for t,a in zip(v,read(Z/f'scan/{scan}.gz')['rows'],strict=True):
        if t['hold'] or t['prior'] or t['donor']in banned or not a['menu']:continue
        assert t['id']==a['key']
        by_area[t['area']].append(t)
    tie=lambda x:sha(raw([label,x]))
    assert len(by_area)==30
    take=Counter();out=[root]
    for _ in range(int(n)):
        for area in sorted(by_area,key=lambda x:tie([x,_])):
            def order(v):
                a=take[v['donor']]
                return (a>=3,0 if a else 1,tie(v['donor']),tie(v['id']))
            r=min(by_area[area],key=order)
            take[r['donor']]+=1
            by_area[area].remove(r)
            out.append(dict(key=r['id'],room=r['room'],rule='balanced',rank=r['rank'],area=area,donor=r['donor'],old=not r['bars']))
    save('schedule/'+label+'.json',dict(scan=scan,rows=out))
    print(len(take),Counter((r['room'],r['old'])for r in out[1:]))
if __name__=='__main__':sample(*sys.argv[1:])
