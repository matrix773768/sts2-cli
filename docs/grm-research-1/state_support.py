"""One fixed command per form and sensor. The selection table is sealed before feedback."""
from state_fit import *
def plan():
    model=js(V/'model.json')
    assert model['anchor']['action']=='Dominate'
    cases=[([a,b],[7,80,24,3,0,0,0,0,0])for b in both(SENSE)for a in both(C)]
    files='state_probe.py state_fit.py state_support.py tabletop.py'.split()
    cfg=dict(lock=now(),examples=put(V/'support.gz',cases),inputs={k:fh(V/k)for k in ('old.gz','face.json','model.json','calibrate.gz')},code={k:fh(k)for k in files},names=C,n_per=24,comparison=['Dominate','StrikeIronclad'],question='all trees',sensors=both(SENSE),metric='paired per new name full projected tree match, root equal within name')
    print(put('response-plan.json',cfg))
def data():
    p=js('response-plan.json')
    assert all(fh(q)==h for q,h in p['code'].items())and all(fh(V/q)==h for q,h in p['inputs'].items())
    questions=unpack(V/'support.gz')
    assert fh(V/'support.gz')==p['examples']
    seen=prefix('support',questions,95682101)
    for b in p['sensors']:
        pairs=[(seq[0],row)for (seq,x),row in zip(questions,seen)if b==seq[1]]
        print(b,[k for k,r in pairs if not r])
        print(put(V/'witness'/(b+'.gz'),pairs))
def readout(sensor,model):
    # No other measurement of the same object enters the estimator.
    deck=js(V/'face.json')
    cfg=model['old'][sensor]
    conversion={tuple(k['reading']):k['preferred']for k in cfg}
    records=[];derived={}
    for name,trace in unpack(V/'witness'/(sensor+'.gz')):
        code,cost,h,b=deck[name]
        if trace:
            first=effect(*trace[:2]);last=effect(*trace[1:])
            # Infer attack multiplicity by measured hits at zero strength. Zero-face armor removal has its own flag.
            count=min(range(1,6),key=lambda k:abs(first[1]-k*h)) if h else 0
            clear=int(h==0 and first[1]==trace[0][2]and first[1]>0)
            valid=last in conversion if isinstance(last,tuple)else tuple(last)in conversion
            if valid:z=conversion[tuple(last)]
            elif sensor==model['anchor']['action']:z=max(0,last[model['anchor']['index']]-model['anchor']['absolute'])
            else:z=conversion[min(conversion,key=lambda k:sum(abs(u-v)for u,v in zip(k,last)))]
            exp_error=sum((first[0]!=cost,first[1]!=count*h+clear*trace[0][2],first[2]!=b,any(first[3:])))
        else:count=int(h>0);z=clear=exp_error=0;valid=False
        derived[name]=[int(z),int(count),clear,bool(trace)]
        records.append(dict(entity=name,sensor=sensor,seen=int(bool(trace)),counter=z,hits=count,clear=clear,unexpected=exp_error,lookup=int(valid)))
    return derived,records
def adapt():
    model=js(V/'model.json')
    result={};view=[]
    for name in both(SENSE):
        result[name],rows=readout(name,model)
        view.extend(rows)
    table('response-support',view)
    print(put(V/'derived.json',result),len(view),sum(r['seen']for r in view),sum(r['unexpected']for r in view))
    print(result[model['anchor']['action']])
if __name__=='__main__':
    for k in sys.argv[1:]:
        with job('response-'+k):dict(plan=plan,data=data,adapt=adapt)[k]()
