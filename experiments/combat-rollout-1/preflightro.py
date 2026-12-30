"""Read frozen and development evidence from another process."""
from evidencero import *
import copy
def sources():
    check()
    for tag in ['pilot','one','arc','broad']:
        p=OUT/'bin'/tag
        b=read(p/'pin.json')
        assert b['exe']==digest(p/'tree9.exe')
        assert all(digest(p/f)==h for f,h in b['generated'].items())
    a=OUT/'bin/arc'
    b=OUT/'bin/broad'
    for name in read(a/'pin.json')['generated']:
        text=(a/name).read_text('utf8')
        assert (b/name).read_text('utf8')==text.replace('let width=if root{15}else{3};','let width=if root{15}else if self.ro.small{8}else{3};')
    import buildro
    src=buildro.setup(buildro.source())
    for k,v in src.items():assert (a/k).read_text('utf8')==v,k
    return {'weights':digest(hp.live.b9.network()),'compact':digest(hp.ft.G1),
           'base':BIND['exe'],'pins':{t:digest(OUT/f'bin/{t}/pin.json')for t in ['pilot','one','arc','broad']}}
def membership():
    s=get('sample.json')
    reg=nine.old.get('registry.json')['worlds']
    used=set();v={}
    for g in ['dev','hard','M','retest']:
        rows=s['split'][g]
        for r in rows:
            w=reg['dev'][r['i']]
            assert (r['group']=='held')==(g!='retest')
            assert r['donor']==sha(raw(w))[:16]
            assert r['prefix']==digest(nine.old.OUT/f"p2/dev/{r['i']:04}.gz")
            assert r['base']==digest(ss.OUT/'base'/(r['id']+'.gz'))
            a=register8.ids.four(w)
            assert len(a)==4 and not used&a;used.update(a)
            z=base(r)
            assert z['status']=='complete'and z['result']['arm']==r['arm']
            if r['arm']=='H':
                pts=[(i,q['t'])for i,q in enumerate(z['result']['rows'])if q['s']]
                indices=[0]+[j for j in range(1,len(pts))if pts[j][1]>=2][:1]
                assert [(a['idx'],a['at'],a['turn'])for a in z['roots']]==[(i,*pts[i])for i in indices]
        v[g]=len(rows)
    assert len(used)==280
    for role,cohort in reg.items():
        if role!='dev':assert all(not register8.ids.four(w)&used for w in cohort)
    return v
def pre():
    pins=sources();counts=Counter()
    for r in entries('M'):
        x=get('m/'+r['id']+'.gz')
        z=x['result']
        assert z['arm']=='M'and z['tape']==base(r)['result']['tape']
        counts.update(M=1,mdec=len(z['math']['quotes']),riskM=sum('R12'in j['report']for j in z['math']['quotes']))
        counts.update(verifyss.validate(x))
    for f in (OUT/'S/pilot').glob('*.gz'):
        q=read(f)
        counts.update(smoke=1)
        for key in ['run','rank']:verifyss.decision(q[key]['s'],counts)
        for v in q['variants']:
            assert v['loaded']==1
            counts.update(mu_match=len(v['runs'])*len(v['slots'])if v==q['variants'][0]else 0,
                          blind_pairs=len(v['runs'])*len(v['slots']),diff_edges=v['work']['checks'])
            for col in v['runs']:
                for trip in col:
                    counts.update(menus_verified=trip[8][11])
                    for t in trip[-1]:
                        if t[5]:
                            menu,prices,j,mu,rank=t[5]
                            assert menu[j][0]==t[0]and rank==minimum(prices)
    for group in ['small','devfit','widepilot']:
        for folder in (OUT/'invariance'/group).glob('*'):
            for f in folder.glob('*.gz'):
                import trialsro
                t=read(f);x=get('path/'+group+'/'+f.name)
                assert trialsro.eq(t)==trialsro.eq(x['runs'][folder.name]['s'])
                audit(t,x['methods'][folder.name],counts)
                counts.update(invariant=1,blind_edges=t['work']['checks']+t['ro'][11])
    for r in roots('dev'):
        pair=get('pair/dev/'+r['key']+'.gz')
        for col,other in zip(*[t['runs']for t in pair['samples'][:2]],strict=True):
            for u,v in zip(col,other,strict=True):
                assert u[:3]+u[4:7]==v[:3]+v[4:7]
                counts.update(same_F=1)
    assert counts['smoke']==12 and counts['same_F']==2304
    for label in ['small','levels','devfit','widepilot']:panelcheck(label)
    before=dict(at=now(),source=pins,counters=counts,roles=membership(),panel=digest(OUT/'sample.json'))
    info('preflight',counts,save('preflight.json',before))
if __name__=='__main__':pre()
