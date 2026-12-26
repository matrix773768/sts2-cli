"""Controlled regression against the unmodified depth kernel. Separate callers for each stop."""
from opt import *
import online4 as prior
def exercise():
    cases=[(s,i,a)for i,s in zip(ORDER,masters('development'))for a in (0,1,4,10,22)]
    store('controls/plan.json',dict(cases=cases,stops=['legal','E3','B1'],cap='single 10, double 6 (RR 5), 3s between layers',first_four='also follow state to cap'))
    boot('parent');lab=Lab();procs={}
    original=prior.hit
    def until(level,row):
        if level=='legal'and row['U']!='inf':return True
        if level not in ('legal','B1')and original(level,row):return True
        if row['t']>=cap or row['cumulative']>=3e9 or level=='B1':
            # Stop without accepting a plan that failed the requested rule.
            return False
        return False
    import inspect
    code=inspect.getsource(prior.run).replace('if hit(level,row):','if until(level,row):').replace("if level.startswith('B')and t>=int(level[1:]):","if level=='B1' or t>=limit5 or row['cumulative']>=3e9:")
    ns=dict(vars(prior),until=until);exec(code,ns)
    for s,i,a in cases:
        cap=ns['limit5']=10 if i in (0,4)else (5 if a==22 else 6)
        for rule in ['legal','E3']+(['B1','state']if a==0 else []):
            p=J/f'controls/{i}-{a}-{rule}.gz'
            if p.exists():continue
            x=ns['run'](lab,i,a,s,rule,procs)
            store(p,x)
            print(i,a,rule,len(x['curve']),x['fallback'],round(x['wall']/1e6),x['loss'],flush=True)
    for z in procs.values():z.close()
    lab.close()
    print(now(),left(),flush=True)
if __name__=='__main__':exercise()
