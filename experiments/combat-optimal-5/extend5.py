"""Try extending every 19913 reverse-order two-turn proof. Original longer
searches stay separate. All viable completions are priced independently."""
from attain5 import *
import attain5 as att
import forgeorder5 as ro
def both(key):
    g,a,b,c=material(key)
    return g,a,b,c+['extend']
def go():
    att.material=both
    cfg=read(V/'plan.json')
    for nm in reversed(cfg['jobs']):
        if left()<3970:return
        k='19913-'+nm
        f=choose5.public(row('19913'),cfg['cards'][nm])
        if not (J/f'reach/forgeafter/{k}/02/result.json').exists():
            width=width5(Game(f),2,0)
            q=layer(k,f,0,2,'extend',16000000,'extend','nxp'+str(width),1600000)
            assert 'value'in q['low']
        z=att.trial(k,2,3,30000000,1400000)
        if z and 'exact'not in z:att.trial(k,2,4,30000000,1400000)
def merge(pub):
    cfg=read(V/'plan.json')
    orig=next(v for v in read(DOC/'SKILL25-PROOF.json')if v['k']=='19913')
    vals={S:tuple(F(v)for v in orig['table'][S][:2])};log=[]
    for nm in cfg['jobs']:
        k='19913-'+nm;f=choose5.public(row('19913'),cfg['cards'][nm])
        d=A/k
        arr=[]
        for q in sorted(d.glob('*/summary.json')):
            r=read(q);assert r['root']==sha(raw(f))
            arr.append(r)
        d0=J/f'reach/forgeafter/{k}'
        stages=[]
        for p in sorted(d0.glob('*/result.json')):
            z=evidence5.norm(p);assert z['root']==sha(raw(f))
            stages.append(z)
        s=evidence5.combine(stages)
        exact=[r for r in arr if r.get('exact')]
        if exact:
            y=F(exact[0]['lo'])
            assert y>=F(s['lower']or 0)and (not s['upper']or y<=F(s['upper']))
            vals[nm]=y,y
        else:
            vals[nm]=max([F(s['lower']or 0)]+[F(v['lo'])for v in arr]),F(s['upper'])if s['upper']else None
        z=next((r for r in stages if r['depth']==2),None)
        if not z:z=evidence5.norm(J/f'reach/extend/{k}/02/result.json')
        assert z['lo']==arr[0]['lo']
        direct=next((v for v in stages if v['depth']==3),None)
        ms=lambda q:q['solve_ms']+q['floor_ms']+q['witness_ms']
        work=sum(x['cpu']+x.get('exact',{}).get('cpu',0) for x in arr)/1e6
        log.append(dict(name=nm,orig=orig['table'][nm][0],lower=str(vals[nm][0]),upper=str(vals[nm][1]),exact=int(vals[nm][0]==vals[nm][1]),
            by_extension=int(bool(exact)),outer=sum(q['boolean'].get('nodes',0)for q in arr),intermediate=z['lo'],direct_ms=ms(direct)if direct else '',
            direct_equal=int(direct['status']=='equal')if direct else '',prefix_ms=ms(z),additional_ms=work,total_ms=ms(z)+work))
    assert len(vals)==26
    q=next(z for z in csv.DictReader((DOC/'SKILL26.csv').open())if z['root']=='19913')
    blade=tuple(F(q['blade_'+v])for v in ('lo','hi'))
    summary=[];evidence=[]
    for label,options in [('25',vals),('26',dict(vals,InfernalBlade=blade)),('relax',dict(vals,InfernalBlade=blade,Stoke=(F(0),None)))]:
        (l,lc),(h,hc)=[w.expectation(K,{k:v[i]for k,v in options.items()})for i in (0,1)]
        assert h!=None and l<=h
        z=dict(root=19913,actions=label,forge_first=orig['minimum']if label=='25'else q['lower'],lower=str(l),upper=str(h),lo=float(l),hi=float(h),closed=int(l==h),stoke_floor=lc['Stoke'])
        summary.append(z);evidence.append(dict(mode=label,lower=lc,upper=hc))
        print(z,now(),flush=True)
    if pub:sheet('EXTENDED',log);sheet('EXTENDED-ORDER',summary);publish('EXTENDED-ORDER-PROOF.json',evidence)
if __name__=='__main__':
    if sys.argv[1]=='go':go()
    if sys.argv[1]in ('report','show'):merge(sys.argv[1]=='report')
