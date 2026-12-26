"""Conditionally close the 26th skill. Blade is released immediately;
its generated attack and the rest of the combat have no forcing rule."""
from nested5 import *
import floor5,reach5,genreport5
from math import comb
def live():
    q=read(DST/'chainB.json')
    assert not q['bad'] and len(q['hist'])==33
    def once():
        p=Probe('g3');m=Machine('nx32');a=stamp(m)
        try:
            x,log=choose5.begin(p,prefix(19913),'SkillPotion','forge')
            assert x==row('19913')
            f=choose5.commit(p,m,x,log,'SkillPotion',choose5.static_cards('SkillPotion'),'InfernalBlade')
            z=release(p,x,f,m,wider);b=stamp(m)
            return dict(log=log,output=z,wall=b[0]-a[0],cpu=b[1]-a[1],peak=b[2])
        finally:p.close();m.close()
    first=once();again=once()
    assert strip(first)==strip(again)
    store(DST/'real.gz',dict(first=first,again=again,at=now()))
    print(first['output']['name'],first['output']['loss'],first['wall']/1e9,now(),flush=True)
def sources():
    return [v['k']for v in read(SRC/'plan.gz')['rows']]
def plan():
    jobs=list(itertools.product(sources(),sorted(offers())))
    assert (DST/'real.gz').exists() and len(jobs)==99
    store(DST/'plan.json',dict(jobs=jobs,at=now(),cap=41000000,ver='nxp',protocol='Skill->Blade->random attack, retain extra exhausted Blade count. Stoke declined.'))
def adapter(f):
    g=Game(f)
    assert len(f['board']['exhaust'])==1
    if g.x[75]:
        tmp=list(g.init);tmp[78]=2;g.init=tuple(tmp)
    return g
def go(j,n,secs):
    plan=read(DST/'plan.json');until=time.monotonic()+secs
    reach5.Game=floor5.Game=adapter
    for k,name in plan['jobs'][j::n]:
        key=k+'-'+name;d=J/'reach/nested'/key
        if (d/'end.json').exists():continue
        g=make(row(k),name);f=template(row(k),name)
        assert adapter(f).init==g.init
        steps=[];t=1
        while t<=16:
            while ram()[1]<7900000000 and left()>4250 and time.monotonic()<until:time.sleep(12)
            if left()<4250 or time.monotonic()>until:return
            w=width5(g,t,0)
            if not w:break
            safe(10e9)
            z=layer(key,f,0,t,'nested',plan['cap'],'nested','nxp'+str(w),2500000)
            steps.append([t,z['status']])
            if z['status']not in ['lower','interval','feasible']or z['solve']['nodes']>plan['cap']*.82:break
            t+=2 if t>=3 and z['solve']['nodes']<plan['cap']//5 else 1
        store(d/'end.json',dict(at=now(),steps=steps))
def report(pub):
    items=[];evidence=[];summary=[]
    for old in read(DOC/'SKILL25-PROOF.json'):
        k=old['k'];new=[]
        for nm in sorted(offers()):
            key=k+'-'+nm
            f=template(row(k),nm);arr=[]
            for p in sorted((J/'reach/nested'/key).glob('*/result.json')):
                r=evidence5.norm(p);assert r['root']==sha(raw(f))
                if r['signature']:assert hashfile(p.parent/read(p)['file'])==r['signature']
                arr.append(r)
            c=evidence5.combine(arr)
            items.append(dict(root=k,draw=nm,**c));new.append(c)
        certified=sum(r['proof']=='equal'for r in new)
        assert len(new)==33
        pool=sorted(choose5.static_cards('SkillPotion'))
        bounds=[];fold=[];counts=[]
        for index,pole in enumerate(['lower','upper']):
            value=None if index and any(not r[pole]for r in new)else sum(F(r[pole]or 0)for r in new)/33
            values={a:F(v[index])if v[index]!='None'else None for a,v in old['table'].items()}
            values['InfernalBlade']=value
            ctr=Counter()
            for hand in itertools.combinations(pool,3):
                action=min(['Skip']+[a for a in hand if a in values],key=lambda a:(values[a]is None,values[a],a=='Skip',a))
                ctr[action]+=1
            assert sum(ctr.values())==2925 and ctr==genreport5.rank(pool,values)
            z=None if any(values[a]is None for a in ctr)else sum(n*values[a]for a,n in ctr.items())/2925
            bounds.append(z);fold.append(value);counts.append(ctr)
        assert bounds[1]is None or bounds[0]<=bounds[1]
        rec=dict(root=k,identity_exact=certified,lower=str(bounds[0]),upper=str(bounds[1]),closed=int(bounds[0]==bounds[1]),
            blade_lo=str(fold[0]),blade_hi=str(fold[1]),prior_lo=old['minimum'],prior_hi=old['feasible'],
            lo=float(bounds[0]),hi=float(bounds[1])if bounds[1]is not None else '',used_low=counts[0]['InfernalBlade'],used_high=counts[1]['InfernalBlade'])
        summary.append(rec);evidence.append(dict(k=k,choices=counts))
        print(rec,now(),flush=True)
    if pub:
        sheet('SKILL26',summary);sheet('NESTED',items);publish('SKILL26-PROOF.json',evidence)
if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd=='live':live()
    if cmd=='plan':plan()
    if cmd=='go':go(*map(int,sys.argv[2:]))
    if cmd in ('show','report'):report(cmd=='report')
