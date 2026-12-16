"""RP11 transfer only. World is the independent unit and both enemies have equal weight."""
from domain12 import *
from rp_report12 import raw_panel,fast,PR,pin,find,sig,CARD,joint,triple,summarize,table,emit,np
from collections import defaultdict
def run():
    gate(0,False)
    rows=fast(PR)['transfer']['rows']
    raw={};missing=[]
    for g in ('TA','TB'):
        raw[g],m=raw_panel(g)
        missing+=m
    records=[];picks=[];bad=set();counts=defaultdict(int)
    for row in rows:
        q=row['question']
        key=q['id'],q['enemy']
        seed=q['seed'];counts[seed]+=1
        assert sig(find(q['id']))==q['digest']
        y=np.stack([raw[g][key] for g in ('TA','TB')])
        assert y.shape==(2,64,8,2)
        if not np.isfinite(y).all():
            bad.add(seed)
            continue
        obs=y.mean(2)*[1,100]
        a,b,c=q['history']
        h=16*a+4*b+c
        d={'history':obs[:,h]}
        actions={'history':h}
        for arm in ('V7',CARD):
            acts=[triple((v[:4],v[4:20],v[20:])) for v in row['hp'][arm]]
            assert acts==row['options'][arm]
            for mode in ('M','X','G'):
                label=arm+'_'+mode
                v=actions[label]=[k[mode] for k in acts]
                d[label]=obs[:,v].mean(1)
                for j,i in enumerate(v):d[label+'#'+str(j)]=obs[:,i]
        for mode in ('M','X'):
            v=actions[mode+'8']=[joint(obs[1-f,:,0])[mode] for f in range(2)]
            d[mode+'8']=obs[[0,1],v]
        records.append((seed,d))
        picks.append(dict(seed=seed,act=q['act'],enemy=q['enemy'],**actions))
    assert all(v==2 for v in counts.values())
    records=[(s,d) for s,d in records if s not in bad]
    emit('transfer_choices.json.gz',dict(items=picks,missing=missing,excluded=sorted(bad)))
    if not records:return
    summary=[];details=[]
    def compare(name,control):
        z=summarize(records,name,control)
        summary.append(dict(method=name,control=control,n=z['n'],hp=z['effect'][0],low=z['ci'][0][0],high=z['ci'][1][0],
                left=z['fold'][0][0],right=z['fold'][1][0],loss=z['candidate_mean'][0],death=z['candidate_mean'][1],
                dead_pp=z['effect'][1],dead_lo=z['ci'][0][1],dead_hi=z['ci'][1][1],better=z['wins'],worse=z['losses']))
        for seed,v in z['per_world'].items():
            details.append(dict(seed=int(seed),method=name,control=control,A=v[0][0],B=v[1][0],
                                hp=(v[0][0]+v[1][0])/2,dead_pp=(v[0][1]+v[1][1])/2))
    for name in records[0][1]:
        if name!='history':compare(name,'history')
    for mode in ('M','X','G'):
        for suffix in ('','#0','#1','#2'):compare(CARD+'_'+mode+suffix,'V7_'+mode+suffix)
    for arm in ('V7',CARD):
        for mode in ('X','G'):compare(arm+'_M',arm+'_'+mode)
    compare('M8','X8')
    table('transfer.csv',summary)
    table('transfer_worlds.csv',details)
    print('transfer',len(counts),len(bad),len(records),len(summary),flush=True)
if __name__=='__main__':run()
