"""Infer a public predictive state and small integer transition rules from old endpoints."""
from state_probe import *
from itertools import product
def infer_instrument():
    q=unpack(V/'old.gz')
    signals={}
    for (ns,x),z in zip(q['requests'],q['observed']):
        row=effect(z[-2],z[-1])
        k=ns[0]if len(ns)==2 else ''
        for j,y in enumerate(row):signals.setdefault((ns[-1],j),{})[k]=y
    score=[]
    for (b,d),rep in signals.items():
        delta=[rep[n]-rep['']for n in both(A)]
        assert min(delta)==0
        score.append(dict(action=b,index=d,count=len(set(delta)),scale=max(delta),absolute=rep['']))
    order=sorted(score,key=lambda k:(-k['count'],k['scale']))
    table('response-instrument',order)
    a=order[0]
    src=signals[a['action'],a['index']]
    coord={k:y-src['']for k,y in src.items()}
    assert set(coord.values())==set(range(a['count']))
    return a,coord
def teach():
    a,coord=infer_instrument()
    anchor=[next(k for k in both(A)if coord[k]==v) for v in sorted(set(coord.values()))]
    print(a,anchor)
    requests=[]
    for k in both(SENSE+OP+A):
        for lead in anchor:
            # Probe a prefix at two strengths, then a third action reads the resulting state.
            for s in (1,4):
                x=[8,80,18,2,s,2,0,0,0]
                requests.append(([lead,k,a['action']],x))
    data=prefix('calibrate',requests,95656101)
    assert all(data)
    put(V/'calibrate.gz',dict(requests=requests,observed=data))
    return a,coord,requests,data
def instrument(z,a):
    return effect(z[-2],z[-1])[a['index']]-a['absolute']
def match(obs,model):
    err=[abs(y-model(x))for x,y in obs]
    return sum(k>0 for k in err),sum(err)
def update(params,x):
    typ,alpha,beta=params
    if typ=='linear':return alpha*x+beta
    if typ=='maximum':return max(x,beta)
    if typ=='product':return x*beta
    raise KeyError(typ)
def damage(params,x):
    # face already includes the measured strength. No native calls.
    count,inc,p,q=params
    h,z=x
    return (h+inc*z)*p//q*count if z else h
def train():
    a,coord,requests,data=teach()
    face=js(V/'face.json')
    z=defaultdict(list)
    for ([starter,k,tail],x),r in zip(requests,data):
        assert len(r)==4
        s=coord[starter];v=effect(r[1],r[2])
        hit=face[k][2]
        assert v[0]==face[k][1]and v[4]==v[5]==0
        assert v[2]==(face[k][3]+r[1][5] if face[k][3]else 0)
        z[k].append((s,instrument(r,a),r[1][4]+hit if hit else 0,v[1],v[3]))
    operators=[['linear',i,j]for i in [1,0,2,3]for j in range(7)]
    operators+=[['maximum',1,j]for j in range(7)]+[['product',1,j]for j in range(7)]
    hits=[[c,t,p,q]for c in (1,2,3)for t in range(5)for p,q in [(1,1),(3,2),(5,4),(2,1),(4,3)]]
    learned={};report=[]
    for k,rows in z.items():
        channels=[[(s,n)for s,n,h,v,g in rows],[((h,s),v)for s,n,h,v,g in rows],[(s,g)for s,n,h,v,g in rows]]
        params=[];total=0
        for u,(samples,pool,fn)in enumerate(zip(channels,[operators,hits,operators],[update,damage,update])):
            vals=[match(samples,lambda x:fn(m,x))for m in pool]
            best=min(vals);indices=[i for i,v in enumerate(vals)if v==best]
            report.append(dict(entity=k,component=['transition','damage','strength'][u],miss=best[0],abs_sum=best[1],options=len(indices),choice=repr(pool[indices[0]])))
            total+=best[0]
            params.append(pool[indices[0]])
        learned[k]=params
        if total:print('miss',k,total,rows)
    # Transfer constructor: most common affine intercept-zero transport and plain hit change.
    common=both(A)
    bank=Counter()
    for k in common:
        trans,dmg,boost=learned[k]
        if face[k][2]:bank[tuple(dmg)]+=1
    shared=bank.most_common(1)[0][0]
    offset=Counter(learned[k][0][1]for k in common if learned[k][0][0]=='linear')
    slope=offset.most_common(1)[0][0]
    # Decode a scalar from any old reader at zero strength. In ties, choose the most frequent prior value.
    obs=unpack(V/'old.gz')
    inverse={}
    for key in both(SENSE):
        curves=defaultdict(Counter)
        for (names,_),r in zip(obs['requests'],obs['observed']):
            if len(names)==2 and names[1]==key:curves[tuple(effect(r[-2],r[-1]))][coord[names[0]]]+=1
        inverse[key]=[dict(reading=val,preferred=max(sorted(counts),key=counts.get),distribution=sorted(counts.items()))for val,counts in curves.items()]
    report0=dict(anchor=a,coord=coord,params=learned,standard=shared,slope=slope,old=inverse,observations=len(data),miss=int(sum(q['miss']for q in report)))
    print('learned',shared,slope,report0['miss'])
    table('response-calibration',report)
    print(put(V/'model.json',report0))
if __name__=='__main__':
    with job('response-teach'):train()
