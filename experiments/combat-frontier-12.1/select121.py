"""Roster and mechanism strata. No price, label, post-selection or future random stream used."""
from pool121 import *
from collections import defaultdict
TYPES=['inventory','demand','draw','target']
def mechanics(x,y):
    if any(t.get('reason')for t in (x,y)):return set()
    a,b=x['m'],y['m']
    ca,cb=x['cuts'][0][0],y['cuts'][0][0]
    ans=set()
    if actor(a)==actor(b) and x['pre'][0]==y['pre'][0]and(inventory(a)!=inventory(b)or a['powers']!=b['powers']):
        ans.add('inventory')
    if x['pre'][0]!=y['pre'][0]and x['hp']!=y['hp']:ans.add('demand')
    # Compare a real draw or pin, or demonstrably different next shuffle populations.
    def actual(c,d):
        return (len(c['top'])+sum(v for _,v in c['bag'])+len(c['bottom'])<5 and len(c['discard'])>len(d['discard']))
    if law(ca) and law(cb) and law(ca)!=law(cb)and (
        a['top']!=b['top'] or a['bag']!=b['bag'] or actual(ca,x['d']['b'])or actual(cb,y['d']['b'])):
        ans.add('draw')
    if (sum(living(e)for e in a['enemies'])>=2 and actor(ca)!=actor(cb))or any(
        dict(ca['powers']).get(k,0)!=dict(cb['powers']).get(k,0)for k in ('Strength','DemonForm')):
        ans.add('target')
    return ans
def qualify(pr,r,source,key):
    a,b=[side(pr,r,v,key,depth=0,target=r['target_index'])for v in r['actions']]
    tags=mechanics(a,b)
    if source not in tags:return None
    if a['m']==b['m']:return None
    if r['other']is not None and any(not distinct(s['m'],r['other'])for s in (a,b)):return None
    cond={k:dict(r['powers']).get(k,0) for k in ['Weak','Frail','Strength','DemonForm']}
    return dict(evidence=[sig(a),sig(b)],tags=sorted(tags),pressure=[threat(t['d']['b'])for t in (a,b)],
        fee=[t['pre'][0]for t in (a,b)],condition=cond,checkpoint=[a['hp'],b['hp']])
def question(r,q):
    k=r['target_index'];other=r['other']
    token=int(sig([r['root'],121,'question'])[:4],16)
    common=dict(task=q,clock=121,origin='M',window=1,policy='end then Plan',phase='D',
        limit=2,target=k,other=None,subject='',reserve=0,block=0,missing='conditional',terminal='no arrival')
    if q=='R1':common.update(op='maxDamage',reserve=1,block=5*(token%2),policy='end D1 open live',unit='damage')
    if q=='R2':common.update(op='minPaid',phase='C',window=2,policy='end D1 open through C2',unit='paid')
    if q=='R3':
        assert other is not None
        common.update(op='afterDown',other=other,window=2,unit='pressure')
    if q=='R4':
        s=next((k for k in ('Weak','Frail') if dict(r['powers']).get(k,0)>0),'Strength')
        common.update(op='paymentIfActive'if s=='Strength'else 'paymentIfExpired',window=2+2*(token%2),subject=s,unit='paid')
    return common
def build(group,count='5',suffix=''):
    guard();t=time.monotonic()
    dev=group=='dev';g=int(dev);n=int(count)
    pool=[x for p in sorted((W/f'menus/{group}').glob('*.gz'))for x in read(p)]
    used=set();cnt=Counter();dn=Counter();failed=[];out=[]
    # Scarce source/task intersections first. No screen on primary label.
    grid=[(s,q)for q in ['R3','R2','R4','R1']for s in ['draw','target','inventory','demand']]
    stop=0
    with closing(Probe())as pr:
        for s,q in grid:
            ordered=[]
            for r in pool:
                if s not in r['options']or r['root']in used or q=='R3' and r['other']is None:continue
                if q=='R2' and not r['attack']and r['turn']>6:continue
                ordered.append(r)
            while ordered and cnt[s,q]<n:
                a=min(ordered,key=lambda x:(dn[x['donor']],sig([121,s,q,x['root']])))
                ordered.remove(a)
                r=dict(a,actions=a['options'][s],source=s,split=group)
                key=1303000000000000+g*10**10+stop;stop+=1
                event=qualify(pr,r,s,key)
                if event is None or q=='R2'and min(event['pressure'])<=0:
                    failed.append([a['root'],s,q,key,event]);continue
                r.pop('options');i=len(out)
                seeds=[1310000000000000+g*10**10+i*10000+j for j in range(8)]
                r.update(query=question(r,q),task=q,plan=q in ('R3','R4'),screen=key,mechanisms=event,seeds=seeds)
                out.append(r)
                used.add(r['root']);dn[r['donor']]+=1;cnt[s,q]+=1
                if i%20==0:guard(False)
            print(group,s,q,cnt[s,q],stop,len(dn),round(time.monotonic()-t,1),flush=True)
    save(W/f'rosters/{group}{suffix}.gz',out)
    save(W/f'rosters/{group}{suffix}.screen.gz',dict(size=len(pool),failed=failed,attempts=stop,donors=dn))
if __name__=='__main__':build(*sys.argv[1:])
