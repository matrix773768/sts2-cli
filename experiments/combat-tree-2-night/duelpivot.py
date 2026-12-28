"""One-decision intervention at the same legal native boundary. Inspect search work by root competitor."""
from duel2 import *
from rungs import measures
K='48_7'
def swap():
    import badlands
    w=ready58()
    fam=unlocked();r=fam[K]
    arms=candidates('Boss')
    old=get('duel-open/48_7-Open.gz')
    cfg=arms['Open']
    cases=[];traces=[]
    with service(TAG52)as h,observe(TAG52)as u,closing(Life())as pr,closing(gates8.Probe('g3'))as obs:
        s=tuple(old['steps'][4]['s']);g=admit(r['frame']|old['facts'])
        for a,c in arms.items():
            guard()
            y=quote2(h,old['initial'],c,1,s)
            z=decode(y)
            hits=y['T']
            first=next(q for q in y['U']if q[0]==0 and q[2]==1)
            for i in range(2):
                f=y['F'][i];info=measures(y,i)
                cmd=' '.join(g.label(t)for t in f[2].to_bytes(f[3],'little'))
                traces.append(dict(arm=a,candidate=i,action=cmd,paid=f[4],draw=f[5],choice=z['j'],
                       direct=f[8]/1e9,afterLayer=first[10+i]/1e9,final=f[-1]/1e9,raw=z['raw'],committed=hits[i][2],
                       units=hits[i][4],D2=info['D2'],D3=info['D3'],group=info['group']))
            if not (OUT/f'duel-point/{a}.gz').is_file():save(f'duel-point/{a}.gz',y)
            else:assert y['F']==get(f'duel-point/{a}.gz')['F']
        base=badlands.quote2
        for a in ['Open','Drift']:
            for b in ['Open','Drift','Delay','Rotate']:
                # Same first decision for every trial. Switch on decision count only.
                index=0;policies=[]
                def call(hp,hand,ignored,flags,state):
                    nonlocal index
                    arm=('Open'if index==0 else a if index==1 else b)
                    if index==1:assert tuple(state)==s
                    index+=1;policies.append(arm)
                    return base(hp,hand,arms[arm],flags,state)
                try:
                    badlands.quote2=call
                    v=live(h,pr,u,TAG52,r,a+'-'+b,cfg,entry=prepare)
                finally:badlands.quote2=base
                assert v['ok'],v.get('error')
                assert json.loads(raw(v['steps'][:4]))==old['steps'][:4]
                assert v['calls'][1]['d']['j']==int(a=='Drift')
                if a==b=='Open':assert json.loads(raw(v['steps']))==old['steps']
                v.update(policy_sequence=policies)
                name='duel-point/'+a+'-'+b+'.gz'
                if not (OUT/name).is_file():save(name,v)
                v=get(name)
                q=lastcold.prove(w,u,r,v,pr,obs)
                for j,(arm,c)in enumerate(zip(policies,v['calls'],strict=True)):
                    x=quote2(h,v['initial'],arms[arm],0,v['steps'][c['index']]['s'])
                    assert x['F']==c['offers']and decode(x)['j']==c['d']['j']
                t=v['steps'][v['calls'][2]['index']-1]
                cases.append(dict(action=a,suffix=b,won=int(v['won']),q=v['calls'][1]['d']['j'],num=t['num'],den=t['den'],
                                  turns=v['steps'][-1]['turn'],settled=v['settled'],**q))
                print(a,b,v['paid'],v['won'],len(v['steps']),flush=True)
    table('DUEL-POINT.csv',traces);table('DUEL-SWAP.csv',cases)
if __name__=='__main__':swap()
