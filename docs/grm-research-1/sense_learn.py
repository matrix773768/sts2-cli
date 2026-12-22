"""Learn updates and deviations from a neutral response. Unknown operators back off to votes among similar faces."""
from sense_data import *
from itertools import product
def argmin(loss,pool):
    scores=[loss(p)for p in pool];best=min(scores)
    i=scores.index(best)
    return pool[i],best,scores.count(best)
def penalty(a,b):return sum(abs(v-w)for v,w in zip(a,b,strict=True))
def state_next(term,u,x0):
    if term==4:return max(u,x0)
    if term==5:return int(u>0)+x0
    return term*u+x0
def value(c,x):
    slope,clip=c
    return slope*(min(x,1)if clip else x)
def hit(profile,z,v):
    a,b,n,m=profile
    return ((v+a*z)*n//m)*b
def delta(c,base,y,x):
    # Compare the public changes to the face and the behavior of an inactive prefix.
    cost,h,b=c
    a=y[4]+h if h else 0
    return [x[0]-cost,x[1]-a*base[0],x[2]-(b+y[5]if b else 0),x[3]-base[1]]
def choose_base(c,rows):
    cost,h,block=c
    counts=[]
    for k,y,x in rows:
        assert x[4:]==[0,0]
        assert x[0]==cost and x[2]==(block+y[5]if block else 0)
        if h:assert x[1]%(h+y[4])==0
        else:assert x[1]==0
        counts.append((x[1]//(h+y[4])if h else 0,x[3]))
    assert len(set(counts))==1
    return list(counts[0])
def fit_one(key,c,zero,trial,carry):
    base=choose_base(c,trial[tuple([0]*len(zero))])
    result=[];book=[]
    for j,x0 in enumerate(zero):
        items=[(z[j],ys,t)for z,data in trial.items() if z[j] for _,ys,t in data]
        def record(stage,loss,pool):
            term,err,ties=argmin(loss,pool)
            book.append(dict(name=key,axis=j,output=stage,n=len(carry[j])if stage=='next'else len(items),options=ties,loss=err,chosen=repr(term)))
            return term
        transition=None
        if carry[j]:
            transition=record('next',lambda p:sum(abs(o-state_next(p,t,x0))for t,o in carry[j]),[1,0,2,3,4,5])
        else:book.append(dict(name=key,axis=j,output='next',n=0,options=0,loss=None,chosen='vote'))
        profiles=[(i,b,n,d)for i in range(5)for b in [base[0],1,2,3]for n,d in [(1,1),(3,2),(4,3),(2,1),(5,4)]]
        profiles=list(dict.fromkeys(profiles)) if c[1] else [(0,0,1,1)]
        damage=record('damage',lambda t:sum(abs(h[1]-hit(t,u,c[1]+y[4]))for u,y,h in items),profiles)
        simple=[(a,b)for b in [0,1]for a in [0,1,-1,2,-2,3,-3,4,-4,5,-5]]
        mods=[]
        for pos in [0,2,3]:
            obs=[(u,delta(c,base,y,r)[pos])for u,y,r in items]
            mods.append(record(('cost','damage','block','gain')[pos],lambda t:sum(abs(v-value(t,u))for u,v in obs),simple))
        result.append([transition,list(damage)]+[list(m)for m in mods])
    return dict(face=c,start=zero,base=base,rules=result),book
def voters(face,bank,j,axis):
    def metric(row):
        cost,h,b=row['face']
        return (bool(h)!=bool(face[1]),abs(cost-face[0]),bool(b)!=bool(face[2]))
    available=[row for row in bank.values()if row['rules'][j][axis] is not None]
    nearest=min(map(metric,available))
    group=[row for row in available if metric(row)==nearest]
    counts=Counter(json.dumps(row['rules'][j][axis])for row in group)
    return json.loads(min(counts,key=lambda k:(-counts[k],k)))
def predict(state,cfg,w):
    cost,h,b=cfg['face']
    mult,buff=cfg['base']
    a=mult*(h+w[4])if h else 0
    d=[cost,a,b+w[5]if b else 0,buff]
    out=[]
    for u,seed,(step,profile,cm,bm,gm)in zip(state,cfg['start'],cfg['rules'],strict=True):
        if u:
            d[0]+=value(cm,u);d[1]+=hit(profile,u,h+w[4])-a
            d[2]+=value(bm,u);d[3]+=value(gm,u)
        out.append(state_next(step,u,seed))
    return d,out
def train():
    meta=js(V/'data.json')
    assert all(fh(V/k)==v for k,v in meta['inputs'].items())
    fields,witness=anchors();pos={k:q for q,k in witness.items()};obs=unpack(V/'old.gz')
    trial=defaultdict(lambda:defaultdict(list));carry=defaultdict(lambda:defaultdict(list))
    for row in obs:
        seq,s,d,states=row
        first=seq[0] if len(seq)>1 else ''
        coord=pos[first]
        if len(seq)==3:
            j=next(i for i,t in enumerate(coord)if t)
            nxt=dict(read_one(row,fields))[j]
            carry[seq[1]][j].append((coord[j],nxt))
        else:
            x=difference(*states[-2:])
            trial[seq[-1]][coord].append((s,states[-2],x))
    face=js(V/'face.json')
    learned={};notes=[]
    for k in OLD:
        model,book=fit_one(k,face[k][1:],meta['zero'][k],trial[k],carry[k])
        learned[k]=model;notes.extend(book)
    packed=json.loads(json.dumps(learned))
    for k,m in packed.items():
        for j,r in enumerate(m['rules']):
            if r[0]is None:r[0]=voters(m['face'],learned,j,0)
    err=Counter()
    for k,v in trial.items():
        for z,rows in v.items():
            for _,ys,t in rows:
                if predict(z,packed[k],ys)[0]!=t[:4]:err[k]+=1
    h=table('multiple-fit',notes)
    print('all differences',err,'nonzero loss',[(r['name'],r['axis'],r['output'],r['loss'])for r in notes if r['loss']][:30])
    for k in ['RageCard','Pounce','Dominate','MoltenFist','IronWave','Impervious','Bully+']:print(k,packed[k])
    print(put(V/'old.json',dict(model=packed,partial=learned,fit=h,misses=err)))
if __name__=='__main__':
    with job('multi-fit'):train()
