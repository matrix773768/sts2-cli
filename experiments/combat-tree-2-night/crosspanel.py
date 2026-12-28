"""Separate native receipts and non-parallel prices on the last supplementary families."""
from tnenv import *
from contextlib import closing
import coldframe
from fractions import Fraction
def profile(code):
    if code=='hn':
        import hnplay as run
        return run,'hn-c'
    if code=='pot':
        import jplay as run
        return run,'jn-c'
    if code=='skill':
        import dplay as run
        return run,'dn-c'
    raise ValueError(code)
def armset(code):
    m,src=profile(code);m.init()
    q=get(src+'/plan.json')
    assert pin(Path(m.__file__))==q['code']
    fam=m.sample();assert list(fam)==q['keys'].split(',')
    good=[k for k in fam if all((OUT/f'{src}/{k}-{a}.gz').exists()and get(f'{src}/{k}-{a}.gz')['ok']for a in q['arms'])]
    print(code,len(fam),len(good))
    return m,src,q,fam,good
def law(m,g,s,t,u,target):
    a=t['a']
    if t['s'][375] and g.greet and not a and target and g.enemy!=140:
        return m.helloproof.law(u,g,s,t,target)
    return 0
def cold(code='hn',title='HN'):
    m,src,q,fam,good=armset(code)
    from northproof import request
    w=m.init();rows=[];failures=[]
    tag=q['tag']
    with m.service(tag)as h,m.observe(tag)as u,closing(m.Life())as pr,closing(m.gates8.Probe('g3'))as obs:
        for k,r in fam.items():
            m.guard()
            if k not in good:
                for a in q['arms']:
                    path=OUT/f'{src}/{k}-{a}.gz'
                    if not path.exists():continue
                    z=get(path)
                    failures.append(dict(key=k,room=r['room'],area=r['area'],donor=r['donor'],arm=a,ok=int(z['ok']),error=z.get('error',''),commands=len(z.get('steps',[]))))
                continue
            for a in q['arms']:
                v=get(f'{src}/{k}-{a}.gz')
                tape=[t['index']for t in v['steps']]
                fs=pr(**r['prefix'],actions=tape,history=True);coldframe.prior(fs[0])
                public=obs(**r['prefix'],actions=tape)
                assert public[0]==r['frame']
                assert all(x=={p:y[p]for p in x}for x,y in zip(public,fs,strict=True))
                checked=coldframe.audit(v,r['frame']|v.get('facts',{}),fs)
                g=m.admit(fs[0]);assert v['initial']==json.loads(raw(dict(code=g.code,state=g.init)))
                event=active=atoms=width=actions=0
                for j,t in enumerate(v['steps']):
                    s=tuple(t['s']);b=t['a'];menu=w.compare8(g,s,u,fs[j])
                    assert sorted(menu)==t['choices']and menu[b]==t['index']
                    if 'Wuppy'in g.rel:assert fs[j]['pet']==s[171]
                    if t['detail'].startswith('PlayCard'):
                        card=fs[j]['board']['hand'][int(m.re.findall(r'\d+',t['detail'])[0])]
                        event+=int(card['kind']in ('HelloWorldCard','Jackpot','Distraction'))
                    target=tuple(v['steps'][j+1]['s'])if j+1<len(tape)else None
                    wide=law(m,g,s,t,u,target) if code=='hn'else 0
                    if wide:
                        active+=1;atoms+=wide
                        continue
                    c,n,turn,d,seq=u.step(g,s,b)
                    assert sum(t for t,z in seq)==d
                    assert c==t['paid']+128*int(not target and not v['won'])
                    if code=='pot' and d==1000 and n==3 and not turn and t['detail'].startswith('PlayCard')and card['kind']=='Jackpot':
                        m.verify(g,s,b,u,fs[j+1]);atoms+=d;active+=1
                    if code=='skill' and d==27 and t['detail'].startswith('PlayCard')and card['kind']=='Distraction':
                        assert sorted(z[139]for _,z in seq)==list(range(179,206))
                        atoms+=d;active+=1
                    def observed(z):
                        if target:return z==target
                        return (not z[123]or not any(z[l]for l in [3,4,5,60,236]))and (min(z[124],z[123]+6)if z[123]else 0)==v['settled']
                    p=Fraction()
                    for num,z in seq:
                        if target and g.enemy==140 and z[243]:
                            if z[:3]!=target[:3]:continue
                            assert u.menu(g,z)==[0]
                            c2,_,tm,d2,roll=u.step(g,z,0)
                            assert not tm and not c2 and sum(amt for amt,_ in roll)==d2
                            p+=Fraction(num*sum(amt for amt,y in roll if observed(y)),d*d2);width+=d2
                        elif observed(z):p+=Fraction(num,d)
                    assert p==Fraction(t['num'],t['den']),(k,a,j,p,t['num'],t['den'])
                    actions+=int(b>=129)
                head,_,stats=request(h,v,dict(r,prefix=dict(r['prefix'],room=r['room'])),k,a)
                assert checked['decisions']==stats['decisions']
                rows.append(dict(key=k,donor=r['donor'],room=r['room'],area=r['area'],arm=a,ver=tag,play=event,grants=active,atoms=atoms,roll=width,
                    high=actions,**checked,raw=stats['raw'],probes=stats['probes'],D2=head[0]['D2'],D3=head[0]['D3']))
    print({x:sum(t[x]for t in rows)for x in 'commands wins decisions grants atoms play roll'.split()})
    table(title+'-NATIVE.csv',rows)
    if failures:table(title+'-OTHER.csv',failures)
def timeit(code,dst):
    m,src,q,fam,keys=armset(code)
    import fieldtest2
    t=fieldtest2.context();stage=q['tag'];arms=list(q['arms'])
    rank=t.get(keys);assert [v['rank']for v in rank]==keys and not any(fieldtest2.blocked(v)for v in rank)
    assert all(fam[r['rank']]['phase']=='development'and r['public']==fam[r['rank']]['public']for r in rank)
    m.keep(dst+'/plan.json',dict(tag=stage,code=code,src=src,ids=keys,arms=arms,program=pin(HOME/'crosspanel.py'),
        plan='Only completed groups, one warmup, rotate P and successors, keep all intervals.'))
    data=t.b.actual(rank);baseline=t.b.Price()
    with closing(m.gates8.Probe('g3'))as probe,closing(m.Life())as life,m.observe(stage)as u,m.service(stage)as h:
        for i,item in enumerate([rank[0]]+rank,-1):
            k=item['rank'];r=fam[k];x=data[item['entry']]
            m.guard();assert x['request']==r['prefix']and x['f']==r['frame']
            bound=baseline.entry(x)
            choices=['P']+arms;start=max(0,i)%len(choices);order=choices[start:]+choices[:start];rec={}
            for a in order:
                if a=='P':
                    p=baseline.baseline(bound);t.b.receipt(probe,x,p)
                    v=dict(arm=a,ok=True,whole=p['clock']['wall'],cpu=p['clock']['cpu'],tape=p['tape'],paid=p['loss'],
                        settled=p['settled'],won=not p['death'],fees=p['bills'],projection=p['hashes'],drink=p['drink'],search=p['search'],more=p)
                else:
                    v=m.live(h,life,u,stage,r,a,m.Setup(**q['arms'][a]),entry=m.admit)
                    z=get(f'{src}/{k}-{a}.gz')
                    assert v['ok']and raw(v['steps'])==raw(z['steps'])
                    assert all(s['offers']==b['offers']and s['d']['quote']==b['d']['quote']for s,b in zip(v['calls'],z['calls'],strict=True))
                rec[a]=v
            save(dst+'/'+(k if i>=0 else 'warm')+'.gz',dict(k=k,order=order,runs=rec))
            print(k,[round(rec[a]['whole']/1e6)for a in order],flush=True)
def costs(dst,title):
    import lateordinary
    def partner(code):
        m,src,q,fam,good=armset(code)
        return fam,src,m.admit,list(q['arms'])
    lateordinary.partner=partner
    lateordinary.report(dst,title)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
