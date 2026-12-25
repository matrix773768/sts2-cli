"""Independent enrollment, split and exact prefix checks. No imports from the planner."""
from cold_lethal import *
def confirm(tag):
    path=D/tag;s=read(path/'start.json');dev=s['domain']=='dev'
    g=read(D/'open.json');groups={};domain=s['domain'];hits=Counter()
    for k,(h,n,d) in g['groups'].items():
        f=D/(k+'.gz');assert fh(f)==h
        items=read(f);groups[k]={r['world_key']for r in items}
        assert n==len(items)==len({r['entry_key']for r in items})and d==len(groups[k])
    kp=A/'combat-kernel-1/run01';assert g['prior']==fh(kp/'closed.json')
    exposed={r['world_key']for r in read(kp/'pilot.gz')+read(kp/'hold.gz')[:read(kp/'verdict.json')['held']]}
    for k,a in groups.items():
        for u,b in groups.items():
            if u!=k:assert not a&b
        if k!='whole':assert not a&exposed
    rows=read(D/(domain+'.gz'))[:s['entries']]
    assert sig(rows)==s['roster']
    count=Counter();seq=[];fees=[];reasons=Counter()
    for i,((m,t),r)in enumerate(zip(walk(path),rows,strict=True)):
        assert m==r['world_key']
        reasons.update(t['reasons'])
        assert sum(t['reasons'].values())==t['decisions']
        assert t['full'] or t['status']=='ActionLimit'
        hits.update(dict(scanned=1,donor_losses=t['donor_loss'],misses=len(t['miss']),decisions=t['decisions'],unresolved=not t['full']))
        fees.append(t['policy'])
        a=t['root']
        assert bool(a)==bool(t['reasons'].get('eligible',0))
        if not a:continue
        pub=a['pub'];b=pub['board'];z=a['target']
        assert a['row']==r and pub['step']==len(a['force'])and b['choice']is None
        assert len(pub['legal'])-int(pub['masked']is not None)>=2
        e,=[v for v in b['enemies']if v['hp']>0];assert z['enemy']==e['hp']+e['block']
        assert z['enemy']<=max(14,1.35*(z['available']+z['future'])+6)
        assert sum(n for v,n in z['mass'])==z['total'] and z['goal']==max(0,z['enemy']-z['future'])
        assert a['committed'] and a['committed'][0]!=pub['masked']
        count[m]+=1;seq.append((count[m],i,a))
        hits.update(dict(eligible=1,origin_lost=t['donor_loss'],P_lost=t['p_end']==0))
    roots=[x[2]for x in sorted(seq)]
    assert roots==read(path/'roots.gz')
    data=dict(splits={k:len(v)for k,v in groups.items()},K_overlap=len(groups['whole']&exposed),source=fh(path/'done.json'),
      groups=len(count),counts=hits,reasons=reasons,reader=fh(Path(__file__)),policy_ms=np.mean(fees)/1e6,roots=fh(path/'roots.gz'))
    record(path/'roster-audit.json',data)
    print(tag,len(count),hits if dev else len(roots))
if __name__=='__main__':confirm(sys.argv[1])
