"""Single-opponent Boomerang. Trigger-selected post-transfer developer cases."""
from coastplus import *
import duel2
MODES={'Open':0,'Expiry':2048,'Credit':4096,'Close':8192,'Joint':12288,'Delay':1024,'Carry':9216,'Rotate':-1}
def approaches(room):
    arms=lineup(room);c=arms['Press']
    return {a:arms['Rotate']if k<0 else replace(c,por=c.por+k*1000)for a,k in MODES.items()}
def keys():
    return [k for k,r in duel2.unlocked().items()if 'SwordBoomerang'in names(r['frame']) and route(r['frame'])=='v55c'
            and not r['prefix']['enc'].startswith('PHROG_')]
def select(tag):
    if tag=='cf6':
        import rapids
        return rapids.setup(),rapids.gate,'w6',['57_7']
    assert tag=='cf55'
    return ready(),current,'v55c',keys()
def run(tag='cf6',dst='age6',arms=','.join(MODES)):
    w,adapter,rules,ids=select(tag)
    fam=duel2.unlocked()
    policies={room:{a:asdict(approaches(room)[a])for a in arms.split(',')}for room in ('Elite','Boss')}
    spec=dict(tag=tag,keys=ids,policies=policies,arms=arms.split(','),rules=rules,policy=pin(executable(tag)),
              source=pin(HOME/'payage.py'),role='Post-selected triggering decks only. No reselection of South, one known stream each.',
              cases={k:fam[k]['public']for k in ids})
    keep(dst+'/lock.json',spec)
    with service(tag)as h,observe(rules)as u,closing(Life())as pr:
        for i,k in enumerate(ids):
            r=fam[k];m=spec['arms'];j=i%len(m)
            for a in m[j:]+m[:j]:
                f=OUT/dst/(k+'-'+a+'.gz')
                if f.exists():continue
                guard()
                v=live(h,pr,u,tag,r,a,Setup(**policies[r['prefix']['room']][a]),entry=adapter)
                save(f,v)
                print(k,a,v.get('won'),v.get('paid'),round(v['whole']/1e6),v.get('error','')[:62],flush=True)
                assert all(p.poll()is None for p in (h,u.p,pr.p))
def cold(dst='age6',label='AGE6'):
    from northproof import request
    plan=get(dst+'/lock.json');tag=plan['tag']
    assert plan['policy']==pin(executable(tag))
    w,adapter,rules,ids=select(tag)
    assert ids==plan['keys']
    fam=duel2.unlocked()
    lastcold.admit=adapter
    rows=[];results=[]
    with service(tag)as h,observe(rules)as u,closing(Life())as pr,closing(gates8.Probe('g3'))as obs:
        for k in ids:
            r=fam[k];room=r['prefix']['room']
            orig=get(dst+'/'+k+'-Open.gz')
            for a in plan['arms']:
                guard();v=get(dst+'/'+k+'-'+a+'.gz')
                row=dict(key=k,room=room,enemy=r['prefix']['enc'],arm=a,ok=int(v['ok']),failure=v.get('error','')[:75])
                if not v['ok']:rows.append(row);continue
                assert v['cfg']==plan['policies'][room][a]
                base=lastcold.prove(w,u,r,v,pr,obs)
                head,first,stats=request(h,v,r,k,a)
                if k=='57_7'and a in ('Open','Rotate'):
                    assert v['steps']==get('rapids3/'+k+'-'+('Press'if a=='Open'else a)+'.gz')['steps']
                ix=next((i for i,(x,y)in enumerate(zip(orig['steps'],v['steps']))if x!=y),-1)
                row.update(**base,ms=v['whole']/1e6,first_changed=ix,same=int(orig['steps']==v['steps']),raw=stats['raw'])
                rows.append(row)
            print(k,[q.get('paid')if q.get('wins')else 'death'for q in rows if q['key']==k],flush=True)
    table(label+'.csv',rows)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
