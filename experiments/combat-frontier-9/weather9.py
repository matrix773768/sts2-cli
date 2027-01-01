"""Same-plan conditional forecast check, using revealed observations only.
First F8-style boundary after the commitment. Keep censored exposures separate."""
from f9 import *
from demand9 import attack,kind,path,threshold,forecast
from public8 import scenario
def stamp(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
def periods(b):
    live=[(i,e) for i,e in enumerate(b['enemies']) if e['hp']>0]
    hp=tuple(e['hp'] for i,e in live)+(0,)*(2-len(live))
    if len(live)<=2:
        first=tuple(attack(e) for _,e in live)+(0,)*(2-len(live))+tuple(e['block']for _,e in live)+(0,)*(2-len(live))+(0,)
        old=scenario(dict(hp=hp),first,4)
        new,trigger,labels=forecast(b,old,'both')
        for j,(i,e)in enumerate(live):
            yield i,e,[(v[j],v[j+2])for v in old],[(v[j],v[j+2])for v in new],trigger,labels[j]
    else:
        # F8 declines these states. Conservative all-risk diagnostic only:
        # extend the reference curve per target, no credit to E1.
        for i,e in live:
            x=attack(e);u=max(5,16//len(live));k=x or u
            p=[(x,e['block'])]+[((k if bool(d%2)==(x==0)else (k*3+u)//5)+d//2,0)for d in range(1,4)]
            yield i,e,p,p,(0,),'crowd'
def assess(n,case,records,rand,flow,ident):
    a=case['plan']['best']['D0E0'];o=case['plan']['o']
    for t in case['trials']:
        if t['a']!=a:continue
        seq=t['frames'][1:]
        for step,(left,right)in enumerate(zip(t['frames'],t['frames'][1:])):
            for i,e in enumerate(left['enemies']):
                if 'Segment'not in kind(e)or e['intent']!='Heal' or i>=len(right['enemies']):continue
                f=right['enemies'][i]
                if f['hp']<=0 or f['kind']!=e['kind']:continue
                rand.append(dict(n=n,u=t['u'],step=step,i=i,slot=kind(f),intent=f['intent'],v=attack(f),power=f['powers'],user=right['powers']))
        flow.append(dict(n=n,u=t['u'],after=int(bool(seq)),win=int(t['hp']>0)))
        if not seq:continue
        b=seq[0]
        key=stamp([b['turn'],b['round'],b['powers'],b['enemies']])
        for pos,e,old,new,wake,label in periods(b):
            name=kind(e);phase=None;pending=None
            for d in range(4):
                q=None;v=None
                if d<len(seq):
                    z=seq[d];slot=z['enemies'][pos] if pos<len(z['enemies'])else None
                    if slot and slot['kind']==e['kind']:
                        if slot['hp']<=0:phase='dead'
                        elif phase=='dead':phase='returned'
                        elif not phase:q=slot
                    else:phase='changed'
                else:
                    if phase is None:phase='winEnd'if t['hp']>0 else 'lossEnd'
                if phase is None:
                    assert q is not None
                    v=attack(q)
                if d==0:assert old[d]==new[d]==(v,e['block'])
                observed=new[d][0]
                if q and len(wake)>1 and d>0:
                    # Conditional transition audit only, never fed back as a root forecast.
                    if pending is None and ((wake[0]>5000 and q['hp']<=wake[0]-5000)or (wake[0]<=5000 and q['hp']<wake[0] and all(not a for a,_ in new[:d]))):
                        pending=d
                    if pending:observed=wake[1+2*(d-pending)]
                records.append(dict(n=n,u=t['u'],key=key,slot=pos,enemy=name,d=d+1,label=label,
                    base=old[d][0],next=new[d][0],shield0=old[d][1],shield1=new[d][1],conditional=observed,
                    reason=phase or '',actual=v,shield=q['block'] if q else None,
                    ok=int(case['plan']['ok']['D1E1']),intent=q['intent'] if q else '',start=e['intent']))
def weighted(data,fn):
    group=defaultdict(list)
    for r in data:group[r['n']].append(fn(r))
    return st.fmean(st.fmean(v)for v in group.values())
def report(data,tag):
    if not data:return None
    cells=defaultdict(list)
    for r in data:cells[r['n'],r['slot'],r['enemy'],r['d']].append(r)
    out=dict(tag=tag,n=len(set(r['n']for r in data)),cells=len(cells),observed=len(data))
    for k,arm in enumerate(('base','next')):
        parts=[]
        for g in cells.values():
            cond=defaultdict(list)
            for r in g:cond[r['key']].append(r)
            delta=lambda x:abs(st.fmean(r[arm]-r['actual']for r in x))
            parts.append(dict(n=g[0]['n'],error=delta(g),
                grouped=sum(delta(x)*len(x)for x in cond.values())/len(g),
                mae=st.fmean(abs(r[arm]-r['actual'])for r in g),
                shield=st.fmean(abs(r['shield'+str(k)]-r['shield'])for r in g),
                brier=st.fmean((int(r[arm]>0)-int(r['actual']>0))**2 for r in g),
                hit=st.fmean((r[arm]==0)==(r['actual']==0)for r in g),
                high=st.fmean((r[arm]>=15)==(r['actual']>=15)for r in g)))
        for metric in parts[0]:
            if metric!='n':out[metric+str(k)]=weighted(parts,lambda p:p[metric])
    out['reduction']=1-out['error1']/out['error0'] if out['error0'] else 0
    return out
def main():
    verify('PAIRS')
    data=[];random=[];flow=[]
    for n in range(96):assess(n,get(W/f'paired/{n}.gz'),data,random,flow,None)
    assert len(flow)==16*96
    risk=[r for r in data if not r['reason']];future=[r for r in risk if r['d']>1]
    stats=[]
    def add(name,subset):
        v=report(subset,name)
        if v:stats.append(v)
    add('first',[r for r in risk if r['d']==1]);add('all',future)
    add('paired',[r for r in future if r['ok']]);add('width',[r for r in future if r['label']!='crowd'])
    add('cycle',[r for r in future if r['label']in ('cycle','threshold')])
    add('quiet',[r for r in future if not r['actual']]);add('high',[r for r in future if r['actual']>=15])
    add('low',[r for r in future if 0<r['actual']<15])
    for d in (2,3,4):add('turn'+str(d),[r for r in future if r['d']==d])
    for k in sorted({r['enemy']for r in future}):add(k,[r for r in future if r['enemy']==k])
    table('WEATHER',stats)
    for r in stats[:11]:print(r['tag'],r['n'],r['observed'],round(r['error0'],3),round(r['error1'],3),round(r['reduction'],3))
    times=defaultdict(list)
    for r in future:times[r['n'],r['slot'],r['u']].append(r)
    complete=[g for g in times.values()if len(g)==3]
    def high(g,k):return next((r['d']for r in g if r[k]>=15),0)
    def errors(g,k):return next((r['d']for r in g if r[k]!=r['actual']),0)
    result=dict(allTrials=len(flow),noBoundary=sum(not r['after']for r in flow),reason=[Counter(r['reason']or 'live'for r in data if r['d']==d)for d in range(1,5)],
        full=len(complete),highTiming={k:sum(high(g,k)==high(g,'actual')for g in complete)for k in ('base','next')},
        mismatch={k:Counter(errors(g,k)for g in times.values())for k in ('base','next')},
        tags=Counter(r['label']for r in future),threshold=Counter('same' if r['next']==r['conditional']else 'altered'for r in future if r['label']=='threshold'),
        extraEvents=len(random))
    print(result)
    # Separate the one-step revealed branch after the revive from live-plan coverage.
    log(W/'weather.gz',dict(all=data,revive=random,starts=flow));log(D/'EXPOSURE.json',result)
if __name__=='__main__':main()
