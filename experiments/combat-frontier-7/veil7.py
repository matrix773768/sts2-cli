"""Replay only. Does not construct or change any proposal. Conditional stream enters the physical world."""
from hub7 import *
from play7 import run1
from f7_projector import launch,version
from swap_f6 import paired
from truth7 import stable
import evidence7
def examples():
    items=[]
    for key,j,kind in [('w1481Normal',0,'draw'),('w0971Boss',7,'potion'),('w0971Boss',8,'choice'),
                      ('w0861Elite',12,'phase'),('w1481Elite',2,'top'),('w1902Weak',5,'act')]:
        z=get(W6/f'tune/C/{key}.gz')
        items.append((kind,j,z))
    for key,j,kind in [('w1122Boss',4,'branch'),('w1392Boss',2,'bonus'),('w0782Normal',11,'restore')]:
        items.append((kind,j,get(W/'standard/N'/(key+'.gz'))))
    for key,j,kind in [('w0022Weak',14,'known'),('w1552Weak',9,'recover')]:
        items.append((kind,j,get(W/'swells/Wave0_2_0_6'/(key+'.gz'))))
    return items
KEYS=[743219,2983407,69317389]
def run(name,binary,modes):
    todo=examples()
    cfg={m:version(m)for m in modes.split(',')}
    guard(True);pulse('hide'+name,True)
    with closing(launch(binary))as e:
        for kind,j,src in todo:
            r=src['case'];b=src['b'];head=src['result']['world']['tape'][:j]
            for m,c in cfg.items():
                for k in [None]+KEYS:
                    task=dict(audit_force=head)
                    if k is not None:task.update(resalt_at=j,resalt_key=k)
                    run1(e,r,b,m,c,W/name/m/(kind+'-'+str(k)+'.gz'),task)
            print(name,kind,flush=True)
        log(H/'jobs'/(name+'.json'),dict(clock=pulse('hidden'+name),cfg=cfg,identity=e.identity()))
def decision(z):
    w=z['result']['world'];l=w['search_log'][0]
    return stable([l,compare.group(z).get(l['step'])])
def verify(name,dest,rule=evidence7.early):
    guard(True);setup()
    jobs=get(H/'jobs'/(name+'.json'))
    results=[]
    with closing(port.Paired())as hidden,closing(pv.Verify())as v:
        for kind,j,src in examples():
            for m in jobs['cfg']:
                folder=W/name/m
                control=get(folder/(kind+'-None.gz'));b=control['b'];w=control['result']['world']
                assert control['offline']['audit_force']==src['result']['world']['tape'][:j]
                z0=decision(control)
                base=v.probe(**pv.hdr(b),actions=w['tape'],init=True)
                proof=dict(tape=w['tape'],won=w['settled'][0]['win'],settled=w['settled'][0]['hp'])
                assert base[-1]['settled']==proof['settled']
                actual=w['search_log'][0]['f6']
                word=actual['commit']
                if 'pick'not in actual:
                    assert actual['outcome']=='single'and not actual['offers']
                evidence7.routes(control,base,rule)
                seqs=[];affected=[]
                for ticket in KEYS:
                    z=get(folder/(kind+'-'+str(ticket)+'.gz'));u=z['result']['world']
                    assert z['offline']['resalt_key']==ticket and z['offline']['resalt_at']==j
                    assert u['depth']['root'][:2]==[base[j]['board'],base[j]['detail']]
                    q0=decision(z)
                    assert z0==q0,(kind,m,ticket,compare.delta(z0,q0))
                    obs=paired(hidden,b,u['tape'],j,ticket)
                    assert obs[-1]['settled']==u['settled'][0]['hp']
                    counts=evidence7.routes(z,obs,rule)
                    changed=[];start=''
                    for i in range(j,min(len(base),len(obs))-1):
                        assert obs[i]['detail']==base[i]['detail'] and obs[i+1]['index']==base[i+1]['index']
                        a,c=obs[i+1].get('board'),base[i+1].get('board')
                        if a!=c:
                            start=i+1
                            changed=['terminal']if not (a and c)else [k for k in a if a[k]!=c[k]]
                            break
                    if changed:
                        assert start>=j+len(word)
                        affected.append(ticket)
                    seqs.append(obs)
                    results.append(dict(mode=m,case=kind,id=z['case']['id'],j=j,ticket=ticket,
                        digest=sig(z0),action=base[j]['detail'][word[0]],path='.'.join(map(str,word)),pick=actual.get('pick',''),
                        offers=actual['offers'],depth=len(actual.get('result7',{}).get('steps',[])),diverge=start,fields='+'.join(changed),roots=counts['roots']))
                print(m,kind,len(affected),flush=True)
                log(W/dest/m/(kind+'.gz'),dict(original=base,conditional=seqs))
    table(dest,results)
if __name__=='__main__':
    if sys.argv[1]=='check':verify(*sys.argv[2:])
    else:run(*sys.argv[1:])
