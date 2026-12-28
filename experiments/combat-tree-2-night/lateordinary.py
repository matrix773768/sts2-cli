"""Matched P clocks and same-command checks in the added development domains."""
from recast import *
import coldframe,fieldtest2
def partner(code):
    if code=='fire':
        ready60()
        return sample(),'stove4',admit60,['Leaf','Tree','Dense']
    if code=='acid':
        setup56()
        return panel(),'dose3',admit,['Leaf','Tree','Class','Dose']
    raise ValueError(code)
def run(code,dst,limit='0'):
    t=fieldtest2.context();stage='v61'
    fam,src,adapt,arms=partner(code)
    z=get(src+'/plan.json');ids=z['keys'].split(',')
    if int(limit):ids=ids[:int(limit)]
    keys=t.get(ids)
    assert [q['rank']for q in keys]==ids and all(not fieldtest2.blocked(q)for q in keys)
    for k in keys:
        old=fam[k['rank']]
        if code=='acid':assert t.key(k)==get('newdom/'+k['rank']+'.gz')['key']
        assert old['phase']=='development' and k['public']==old['public']
    keep(dst+'/plan.json',dict(tag=stage,code=code,src=src,ids=ids,
        arms={a:z['arms'][a]for a in arms},program=pin(HOME/'lateordinary.py'),
        paired='warm up with first case. Rotate P then declared arms. Once, no removal or promotion.'))
    readings=t.b.actual(keys);ref=t.b.Price()
    with closing(gates8.Probe('g3'))as probe,closing(Life())as life,observe(stage)as u,service(stage)as h:
        for j,key in enumerate([keys[0]]+keys,-1):
            guard();k=key['rank'];r=fam[k]
            x=readings[key['entry']]
            assert x['request']==r['prefix']and x['f']==r['frame']
            bound=ref.entry(x)
            allarms=['P']+arms;i=max(0,j)%len(allarms)
            order=allarms[i:]+allarms[:i]
            data={}
            for a in order:
                if a=='P':
                    p=ref.baseline(bound);t.b.receipt(probe,x,p)
                    v=dict(arm=a,ok=True,whole=p['clock']['wall'],cpu=p['clock']['cpu'],tape=p['tape'],paid=p['loss'],
                        settled=p['settled'],won=not p['death'],fees=p['bills'],projection=p['hashes'],drink=p['drink'],search=p['search'],more=p)
                else:
                    cfg=Setup(**z['arms'][a])
                    v=live(h,life,u,stage,r,a,cfg,entry=adapt)
                    assert v['ok'],v.get('trace','?')
                    prev=get(f'{src}/{k}-{a}.gz')
                    assert raw(v['steps'])==raw(prev['steps']),[(i,[t for t in x if raw(x[t])!=raw(y[t])])for i,(x,y)in enumerate(zip(v['steps'],prev['steps']))if raw(x)!=raw(y)][:3]
                    for s,b in zip(v['calls'],prev['calls'],strict=True):
                        assert s['offers']==b['offers']and s['d']['quote']==b['d']['quote']
                data[a]=v
            name=f'{dst}/{k if j>=0 else "warm"}.gz'
            save(name,dict(order=order,k=k,runs=data))
            print(k,[(a,data[a]['paid'],round(data[a]['whole']/1e6))for a in order],flush=True)
def report(dst,label):
    z=get(dst+'/plan.json');fam,src,adapt,arms=partner(z['code'])
    rows=[]
    with closing(gates8.Probe('g3'))as tester,closing(Life())as probe:
        for k in z['ids']:
            r=fam[k];req=r['prefix'];v=get(dst+'/'+k+'.gz')
            full=v['runs'];assert v['k']==k and set(full)=={'P',*arms}
            for a in v['order']:
                q=full[a];actor=a=='P'
                cmds=q['tape']if actor else [s['index']for s in q['steps']]
                x=tester(**req,actions=cmds);f=x
                if not actor:
                    f=probe(**req,actions=cmds,history=True)
                    coldframe.prior(f[0])
                    for u,y in zip(x,f,strict=True):assert u=={j:y[j]for j in u}
                proof=coldframe.audit(q,r['frame']|q.get('facts',{}),f,actor)
                verbs=[u['detail'][i]for u,i in zip(x[:-1],cmds,strict=True)]
                stokes=[]
                for t,b in zip(x[:-1],verbs):
                    if b.startswith('PlayCard'):
                        c=t['board']['hand'][int(re.findall(r'\d+',b)[0])]
                        if c['kind']=='Stoke':stokes.append(len(t['board']['hand'])-1)
                rows.append(dict(rank=k,donor=r['donor'],area=r['area'],room=r['room'],arm=a,
                     index=v['order'].index(a),wall_ms=q['whole']/1e6,cpu_ms=q['cpu']/1e6,ratio=q['whole']/full['P']['whole'],
                     first=x[0]['detail'][cmds[0]],stoke=len(stokes),generated=sum(stokes),**proof))
    table(label+'.csv',rows)
    print(label,len(rows),sum(q['commands']for q in rows),max(q['ratio']for q in rows))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
