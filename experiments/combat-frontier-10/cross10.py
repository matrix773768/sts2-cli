"""Exploratory 2x2 off the timed arena. No cross-arm information is provided at a decision."""
from arena_f10 import *
import arena_f10 as engine
from cold_f10 import tr
import cold_f10 as cold
import gc
EXPS=['N2-Plan','Plan-N2','N2-N1','N1-N2']
def prepare():
    verify('FINAL')
    pin('CROSS',dict(scope='All 154. Seed zero. After timing only. Exploratory, not for selecting the deployed seed.',
      cuts=EXPS,boundary='first regular >=2-commitment final comparison vs later such comparisons. Native shortcuts unchanged.',
      validation='re-execute both off diagonals for each distinct first commitment. Reuse the second policy if both issue the identical first word or there is no eligible comparison. Same-commitment spot check in each cell.',
      metric='same four-cell score; mean symmetric allocation of interaction. Not forced-world rollout value.'),
      [D/'FINAL.json',E/'cross10.py',E/'arena_f10.py',E/'cold_f10.py',H/'confirm.gz'])
def first(z):
    for v in z['result']['world']['search_log']:
        f=v['f6'];a=f.get('result7',{})
        if len(f.get('offer',{}).get('words',[]))>=2 and (a.get('neural10')or len(a.get('steps',[]))>1):
            return (v['step'],f['offer']['words'],f['pick'])
    return None
def jobs():
    verify('CROSS')
    checks=set();items=[]
    for i,(r,b)in enumerate(panel('confirm')):
        k=r['id'];data={m:first(get(W/'forward'/m/(k+'.gz')))for m in ('N2','N1','Plan')}
        for e in EXPS:
            a,c=e.split('-');prev=data[a];other=data[c]
            if prev==None:assert other==None
            else:assert prev[:2]==other[:2]
            changed=prev!=other
            flag=(r['cell'],e)
            force=not changed and flag not in checks
            if force:checks.add(flag)
            items.append(dict(i=i,id=k,exp=e,cell=r['cell'],donor=r['donor'],first=prev,distinct=int(changed),run=int(changed or force)))
    log(W/'cross_jobs.gz',items)
    print('cross',len(items),sum(t['distinct']for t in items),sum(t['run']for t in items),flush=True)
class Swap(Score):
    def final(self,pick,scores,reason):
        global count
        if len(self.words)<2:return f7.PhaseAware.final(self,pick,scores,reason)
        arm=self.cfg['cross10'].split('-')[int(count!=0)];count+=1
        if arm=='Plan':return f7.PhaseAware.final(self,pick,scores,reason)
        self.cfg=dict(self.cfg,neural10=arm)
        return super().final(pick,scores,reason)
def work(name,part,parts):
    idx=panel('confirm');verify('CROSS')
    for t in [row for row in get(W/'cross_jobs.gz') if row['run']][int(part)::int(parts)]:
        p=W/name/t['exp']/(t['id']+'.gz')
        if p.exists():continue
        r,b=idx[t['i']];assert r['id']==t['id']
        yield t,p,r,b
def run_cross(part='0',parts='1'):
    global count
    todo=list(work('cross',part,parts));tick('cross'+part,True)
    with ExitStack()as ctx:
        e=connect(ctx);public7.dispatch=Swap
        for i,(t,p,r,b)in enumerate(todo):
            guard(False);count=0;engine.FLOW.clear();engine.CLIENT.memo.clear()
            x=e.run(b,dict(j.cfg('Plan'),cross10=t['exp']))
            z=dict(case=r,b=b,mode=t['exp'],cfg=e.opts,result=x,offline=None)
            v=first(z)
            assert (list(v)if v else None)==t['first']
            log(p,z)
            if i%15==0:print('cross',part,i,len(todo),flush=True);tick('cross'+part)
        assert not e.identity()['denied']
        log(H/('cross'+part+'_'+str(time.time_ns())+'.json'),dict(identity=e.identity(),finish=tick('cross'+part)))
def audit_cross(part='0',parts='1'):
    todo=list(work('mixed',part,parts));tick('mixed'+part,True)
    h.setup();cold.WEIGHTS=cold.weights()
    with closing(h.pv.Verify())as v:
        for i,(t,p,r,b)in enumerate(todo):
            guard(False)
            z=get(W/'cross'/t['exp']/(t['id']+'.gz'))
            assert z['case']==r and z['b']==b and z['cfg']['cross10']==t['exp']
            first0=first(z);assert (list(first0)if first0 else None)==t['first']
            if not t['distinct']:
                ref=get(W/'forward'/t['exp'].split('-')[1]/(t['id']+'.gz'))
                assert tr.lens(z)==tr.lens(ref)
            entry=h.entry(r,v.probe);assert entry['prefix']==b
            proof=tr.cold(v,entry,b,z)
            steps=[]
            def audit(cfg,a,values,stats):
                if len(values)>1 or a.get('neural10'):
                    arm=t['exp'].split('-')[int(bool(steps))];steps.append(arm)
                    assert a.get('neural10',{}).get('arm','Plan')==arm
                    return cold.check(dict(cfg,neural10=arm),a,values,stats)
                return cold.check(cfg,a,values,stats)
            stats=tr.validate_native(z,proof,audit)
            log(p,dict(proof=proof,counts=stats,arms=steps))
            if i%10==0:tick('mixed'+part);print('check',part,i,len(todo),flush=True)
def summary():
    import numpy as np
    data=get(W/'cross_jobs.gz');obs=defaultdict(dict);cells={};donors={};out=[]
    for t in data:
        k=t['id'];e=t['exp'];a,c=e.split('-');cells[k]=t['cell'];donors[k]=t['donor']
        raw=get(W/'review'/(k+'.gz'))
        for m in (a,c):obs[k][m]=next(v['hp']for v in raw['rows']if v['mode']==m)
        value=get(W/'mixed'/e/(k+'.gz'))['proof']['native']['settled'] if t['run'] else obs[k][c]
        obs[k][e]=value
        out.append({k:v for k,v in t.items()if k!='first'}|dict(hp=value,firstArm=obs[k][a],laterArm=obs[k][c]))
    table('CROSSED',out)
    assert len(obs)==154 and len(data)==616
    ds=sorted(set(donors.values()))
    w=np.random.default_rng(12010).multinomial(len(ds),[1/len(ds)]*len(ds),10000)
    weights=np.vstack([np.ones((1,len(ds))),w])
    report=[]
    for other in ('Plan','N1'):
        names=[other,'N2-'+other,other+'-N2','N2'];pieces=[]
        for cell in CELLS:
            ix=[i for i,d in enumerate(ds)if any(cells[k]==cell and donors[k]==d for k in obs)]
            arr=np.array([[st.mean(obs[k][m] for k in obs if donors[k]==ds[i]and cells[k]==cell)for m in names]for i in ix])
            valid=weights[:,ix]
            pieces.append((valid@arr)/valid.sum(axis=1,keepdims=True))
        u,x,y,j=np.mean(pieces,axis=0).T
        def row(k,v):
            report.append(dict(ref=other,term=k,mean=float(v[0]),low=float(np.quantile(v[1:],.025)),high=float(np.quantile(v[1:],.975))))
        for k,v in zip(names,(u,x,y,j)):row(k,v)
        row('firstOnly',x-u);row('laterOnly',y-u);row('interaction',j-x-y+u)
        row('firstSymmetric',(x-u+j-y)/2);row('laterSymmetric',(y-u+j-x)/2)
    table('CROSS-BY',report)
    print([(r['ref'],r['term'],round(r['mean'],3))for r in report],flush=True)
if __name__=='__main__':
    gc.disable()
    {'prepare':prepare,'jobs':jobs,'play':run_cross,'audit':audit_cross,'summary':summary}[sys.argv[1]](*sys.argv[2:])
