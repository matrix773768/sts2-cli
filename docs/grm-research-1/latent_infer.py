"""Lock per-entity rule transfer, full routes and acquisition value. No native labels in inference."""
from latent_rules import *
from turn_forecast import recommend
import tabletop as env
SYSTEMS=[(f'{tag}{n}',tag,n)for tag in ('shared','short')for n in (0,1,2,4,8)]+[('defense1','blocked',1),('once1','once',1)]
def adapt():
    classes=js(F/'classes.json')
    hold=js(F/'support-lock.json')
    assert hold['classes']==fh(F/'classes.json')and classes['code']==fh('latent_rules.py')
    support=unpack(F/'witness.gz')
    params={};log=[]
    for arm,mode,n in SYSTEMS:
        params[arm]={}
        for u in support:
            ids=([0]if mode=='blocked'else classes['order'])[:n]
            rows=[u['seen'][str(i)]for i in ids if str(i)in u['seen']]
            delta=rows[0]['delta']if rows else [0,0]
            assert all(r['delta']==delta for r in rows)
            prior=classes['prior']if rows and mode!='short'else []
            t,wrong,tie=select([v['q']for v in rows],prior)
            # Without a new observation use the null transition even if other classes are frequent.
            if not rows:t=0
            life=1 if mode=='once'else hold['duration']
            params[arm][u['name']]=(t,life,delta)
            log.append(dict(arm=arm,entity=u['name'],budget=n,actual=len(rows),rule=t,transform=repr(LIB[t]),duration=life,delta=repr(delta),wrong=wrong,ties=len(tie)))
    table('latent-fit',log)
    return params
def create(deck):
    rng=np.random.default_rng(550021)
    out=[]
    assert not set(CHECK)&{k.rstrip('+') for k,s in READ}
    for name in keys(NEW+PROBE):
        for j in range(16):
            hand=rng.choice(CHECK,3,replace=False).tolist()
            hand=[k+'+'*int(i) for k,i in zip(hand,rng.integers(2,size=3))]+[name]
            cards=[deck[k]for k in hand]
            t=int(rng.integers(5,21))
            x=[int(rng.integers(lo,hi+1))for lo,hi in [(3,5),(18,80),(0,16),(0,6),(0,5),(0,4)]]+[0]*3
            serial=73994110+len(out)
            # Base and add-one tree run with common native seed. Never append to the old locks.
            cmds=[env.cmd(serial,cards[:i],x)for i in (3,4)]
            out.append(dict(name=name,section='main'if name.rstrip('+')in NEW else'stress',j=j,names=hand,cards=cards,pressure=t,x=x,seed=serial,commands=cmds))
    return out
def predict():
    assert not (F/'reference.gz').exists()
    params=adapt();deck=js(F/'actions.json');cases=create(deck)
    stub=dict(public=put(F/'public.gz',cases),source={k:fh(k)for k in ['latent_sample.py','aliases.py','latent_infer.py','latent_rules.py','latent_stats.py','turn_forecast.py','tabletop.py']},inputs={p:fh(F/p)for p in ('support-lock.json','classes.json','source.gz','witness.gz','actions.json')},n=len(cases),primary=['shared1','short1'],metric='entire legal projected action tree',methods={})
    budget={}
    for name,p in params.items():
        start=time.perf_counter();log=[];nodes=0
        for r in cases:
            hands=[alternatives(r['x'],r['cards'][:w],r['pressure'],3,p[r['name']])for w in (3,4)]
            log.append([recommend(hands),hands]);nodes+=sum(len(w)for w in hands)
        stub['methods'][name]=put(F/'forecasts'/(name+'.gz'),log)
        budget[name]=dict(nodes=nodes,time=time.perf_counter()-start)
    put(F/'usage.json',budget)
    print(put('latent-lock.json',stub))
if __name__=='__main__':
    with job('latent-lock'):predict()
