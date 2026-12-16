"""Fixed public continuation. Called with one revealed menu at a time, never the donor of the test suffix."""
from inference7 import *
from time import perf_counter
import orjson

def digest(value):
    return hashlib.sha256(orjson.dumps(value,option=orjson.OPT_SORT_KEYS)).hexdigest()

def advance(s,offer,i):
    assert len(offer)==4 and offer[-1] is None and all(offer[:3]) and type(i) is int and 0<=i<4
    return s if i==3 else dict(s,deck=s['deck']+[offer[i]])

def oracle(pool,atlas,net):
    @torch.inference_mode()
    def query(states,enemy):
        x=Batch7([(inputs(s,'full'),enemy) for s in states],atlas,'cpu')
        costs=predict(net,x)[:,1].astype(float)
        assert np.isfinite(costs).all()
        return costs
    def decide(s,offer,e,step,depth):
        # Equal root query counts for depth 3 (16 suffixes) and 5 (8 suffixes).
        start=perf_counter()
        assert depth in (1,3,5) and 0<=step<=4 and s['act']==1
        region=s['region']
        horizon=min(depth,5-step)
        children=[advance(s,offer,j) for j in range(4)]
        schedule=[]
        if horizon==1:
            val=query(children,e)
            calls=4
            leaves=4
        else:
            samples=16 if depth==3 else 8
            # Fixed panel per region and step. Different actions take the same integral menu sequence.
            schedule=sorted(pool[region],key=lambda x:digest(['chance7',region,step,x['id']]))[:samples]
            assert len(schedule)==samples
            live=children*samples
            calls=0
            for q in range(1,horizon):
                candidates=[]
                for j,state in enumerate(live):
                    menu=schedule[j//4]['offers'][step+q]
                    candidates.extend(advance(state,menu,i) for i in range(4))
                grid=query(candidates,e).reshape(len(live),4)
                calls+=len(candidates)
                # No future menu or value of an earlier prefix enters this greedy continuation.
                live=[candidates[j*4+int(row.argmin())] for j,row in enumerate(grid)]
            val=grid.min(axis=1).reshape(samples,4).mean(axis=0)
            leaves=len(candidates)
        return dict(chosen=int(val.argmin()),means=val.tolist(),at=step,depth=depth,horizon=horizon,
                    donors=[x['id'] for x in schedule],calls=calls,leaves=leaves,kept=4*max(1,len(schedule)),
                    pruning=0,seconds=perf_counter()-start)
    return decide

def rollout(decide,s,offers,e):
    # Environment holds the hidden suffix. The controller sees only the current options.
    assert len(offers)==5
    first={str(d):decide(s,offers[0],e,0,d) for d in (1,3,5)}
    assert first['3']['calls']==first['5']['calls']==512
    def forward(j,d):
        state=advance(s,offers[0],j)
        actions=[j]
        steps=[]
        for i in range(1,5):
            result=decide(state,offers[i],e,i,d)
            actions.append(result['chosen'])
            state=advance(state,offers[i],actions[-1])
            steps.append(result)
        return dict(actions=actions,steps=steps)
    continuations=[forward(j,1) for j in range(4)]
    rolling={k:(continuations[v['chosen']] if k=='1' else forward(v['chosen'],int(k))) for k,v in first.items()}
    moves=[x['actions'] for x in continuations]
    for v in rolling.values():
        if v['actions'] not in moves:moves.append(v['actions'])
    return dict(first=first,common=continuations,rolling=rolling,moves=moves)
