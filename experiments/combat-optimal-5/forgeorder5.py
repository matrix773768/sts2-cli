"""Reverse the fixed order of the two public potions on development 19913.
No future information chooses an action. Compare only like action sets."""
from afterforge2 import *
import whitestudy5 as w,nestudy5 as nest
V=HERE2/'reverse'
def first(cards):
    def once(pick):
        p=Probe('g3');m=Machine('nx32')
        try:
            a=stamp(m)
            log=start(p,prefix(19913))
            if pick is None:
                scores={}
                for nm in [S]+[n for n in log['choices']if n in cards and n!=X]:
                    scores[nm]=choose5.rate(row('19913'),cards.get(nm),m)
                pick=min(scores,key=lambda n:(scores[n]['v'],n==S,n))
                log['scores']=scores
            f=reveal(p,log,pick)
            root=row('19913')
            assert choose5.public(root,cards.get(pick))['board']==f['board']
            z=release(p,root,f,m,wider)if pick==X else choose5.finish(p,m,f,wider)
            b=stamp(m)
            return dict(log=log,path=z,cpu=b[1]-a[1],wall=b[0]-a[0],peak=b[2])
        finally:p.close();m.close()
    for pick in (None,S,X):
        l=once(pick);r=once(pick)
        assert strip(l)==strip(r)
        if pick==X:
            x=read(DST/'real.gz')['first']['output']
            assert l['path']['name']==x['name'] and l['path']['loss']==x['loss']
        store(V/f'{pick}.gz',dict(first=l,cold=r,at=now()))
        print(pick,l['log']['choose'],l['path']['loss'],l['wall']/1e9,now(),flush=True)
def plan(tag):
    q=read(HERE2/f'{tag}.json')
    assert not q['fail']and min(q['counts'].values())>0
    cards=q['cards']
    first(cards)
    jobs=sorted(set(cards)-{X});random.Random(736).shuffle(jobs)
    store(V/'plan.json',dict(at=now(),ver='nxp',qa=tag,cards=cards,jobs=jobs,src=hashfile(HOME/'forgeorder5.py')))
def work(j,n):
    cfg=read(V/'plan.json')
    assert cfg['src']==hashfile(HOME/'forgeorder5.py')
    for nm in cfg['jobs'][j::n]:
        k='19913-'+nm;end=J/f'reach/forgeafter/{k}/end.json'
        if end.exists():continue
        f=choose5.public(row('19913'),cfg['cards'][nm])
        g=Game(f);levels=[];t=1
        while t<=16:
            while ram()[1]<8200000000 and left()>3930:time.sleep(10)
            if left()<3930:return
            wid=width5(g,t,0)
            if not wid:break
            z=layer(k,f,0,t,'forgeafter',45000000,'forgeafter','nxp'+str(wid),2500000)
            levels.append((t,z['status']))
            if z['status']not in ('lower','interval','feasible')or z['solve']['nodes']>35000000:break
            t+=2 if t>=3 and z['solve']['nodes']<4000000 else 1
        store(end,dict(at=now(),levels=levels))
def report(pub):
    cfg=read(V/'plan.json')
    orig=next(v for v in read(DOC/'SKILL25-PROOF.json')if v['k']=='19913')
    vals={S:tuple(F(v)for v in orig['table'][S][:2])}
    table=[]
    for nm in cfg['jobs']:
        f=choose5.public(row('19913'),cfg['cards'][nm]);layers=[]
        for p in sorted((J/f'reach/forgeafter/19913-{nm}').glob('*/result.json')):
            z=evidence5.norm(p);assert z['root']==sha(raw(f))
            if z['signature']:assert z['signature']==hashfile(p.parent/read(p)['file'])
            layers.append(z)
        b=evidence5.combine(layers);table.append(dict(skill=nm,before=orig['table'][nm][0],**b))
        vals[nm]=F(b['lower']or 0),F(b['upper'])if b['upper']else None
    # Only Infernal Blade changes level in the exhausted pile. Its cost
    # is already zero. No other card inspects the level in this start.
    up=cfg['cards'][X];assert up['level']==1 and up['cost']==0
    for nm in sorted(offers()):
        a=template(row('19913'),nm);b=copy.deepcopy(a);b['board']['exhaust']=[up]
        old=nest.adapter(a);new=nest.adapter(b)
        assert (old.code,old.init)==(new.code,new.init)
    q=next(z for z in csv.DictReader((DOC/'SKILL26.csv').open())if z['root']=='19913')
    blade=tuple(F(q['blade_'+v])for v in ('lo','hi'))
    assert len(vals)==26
    summary=[];evidence=[]
    for label,options in [('25',vals),('26',dict(vals,InfernalBlade=blade)),('relax',dict(vals,InfernalBlade=blade,Stoke=(F(0),None)))]:
        (l,lc),(h,hc)=[w.expectation(K,{k:v[i]for k,v in options.items()})for i in (0,1)]
        assert h!=None and l<=h
        z=dict(root=19913,actions=label,forge_first=orig['minimum']if label=='25'else q['lower'],lower=str(l),upper=str(h),lo=float(l),hi=float(h),closed=int(l==h),stoke_floor=lc['Stoke'])
        summary.append(z);evidence.append(dict(mode=label,lower=lc,upper=hc))
        print(z,now(),flush=True)
    if pub:sheet('FORGE',table);sheet('FORGE-ORDER',summary);publish('FORGE-ORDER-PROOF.json',evidence)
if __name__=='__main__':
    if sys.argv[1]=='plan':plan(sys.argv[2])
    if sys.argv[1]=='run':work(*map(int,sys.argv[2:]))
    if sys.argv[1]in ['show','report']:report(sys.argv[1]=='report')
