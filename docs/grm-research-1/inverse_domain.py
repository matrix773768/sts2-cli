"""Inverse constraints for generated number tasks. Only nonnegative operations are allowed."""
from numbers_io import *
LARGE=100_000_000
# A residual hole on the right. op=2 is atom minus residual, op=3 residual minus atom.
ATOMS=list(range(SIZE))+[(o,i,j) if o<3 else (2,j,i) for i,j,o in ACTIONS]
ATOM_ID={a:i for i,a in enumerate(ATOMS)}
def count(e):
    return 1 if isinstance(e,(int,str))else count(e[1])+count(e[2])
def fieldmask(e):
    return 1<<int(e) if isinstance(e,int)else fieldmask(e[1])|fieldmask(e[2])
BIT=np.array([fieldmask(a)for a in ATOMS],np.int64)
FORM=np.array([0]*SIZE+[1+t for i,j,t in ACTIONS],np.int64)
FAN=len(ATOMS)*4
def atom_id(e):
    if not isinstance(e,int)and e[0]<2:
        e=(e[0],*sorted(e[1:]))
    return ATOM_ID[e]
def assemble(path):
    # nonfinal tokens encode 4*atom+op; terminal is FAN+atom
    path=[int(i)for i in path if i>=0]
    assert path[-1]>=FAN and all(j<FAN for j in path[:-1])
    tree=ATOMS[path[-1]-FAN]
    for n in path[-2::-1]:
        a,t=divmod(n,4)
        tree=(t,ATOMS[a],tree)if t<3 else(2,tree,ATOMS[a])
    assert fieldmask(tree).bit_count()==count(tree)
    return tree
def inverse(y,z,v,t):
    # CPU creation only. Python scalar implementation for verification as well.
    if t==0:return np.maximum(y-v,0),np.where(z>=LARGE,LARGE,z-v)
    if t==1:
        divisor=np.maximum(v,1)
        low=(y+divisor-1)//divisor
        return low,np.where(v==0,np.where(y==0,LARGE,-1),np.where(z>=LARGE,LARGE,z//divisor))
    if t==2:return np.maximum(v-z,0),np.where(y==0,LARGE,v-y)
    return np.where(y>0,y+v,0),np.minimum(z+v,LARGE)
def all_atoms(x):
    a=x[:,ix[::4,0]];b=x[:,ix[::4,1]]
    return np.concatenate((x,np.stack([a+b,a*b,np.maximum(a-b,0),np.maximum(b-a,0)],2).reshape(len(x),-1,x.shape[-1])),axis=1)
def dataforms(f,start=0):
    if f=='v':return start
    return (f[0],dataforms(f[1],start),dataforms(f[2],start+count(f[1])))
def encoding(a,b,t,flip=False):
    return 4*atom_id(a)+(3 if flip and t==2 else t)
def traces(f):
    # Every legal parse in the grammar as-written, not closure under distributivity.
    if count(f)<=2:return [[FAN+atom_id(f)]]
    t,a,b=f;out=[]
    if count(a)<=2 and count(a)<=count(b):
        out.extend([[encoding(a,b,t)]+u for u in traces(b)])
    if count(b)<=2 and count(b)<=count(a):
        out.extend([[encoding(b,a,t,True)]+u for u in traces(a)])
    return out
def relabel(n,order):
    finish=n>=FAN
    e=ATOMS[n-FAN if finish else n//4]
    def rep(z):return int(order[z]) if isinstance(z,int)else(z[0],rep(z[1]),rep(z[2]))
    k=atom_id(rep(e))
    return k+FAN if finish else k*4+n%4
@lru_cache(None)
def spec(top=4,pool='source'):
    # Present a random visited residual for length at least three.
    out={}
    for k in range(3,top+1):
        items=[]
        for i,f in enumerate(forms(k)):
            if pool=='source' and allocation(f,k)!='source':continue
            if pool=='extend' and k<=4 and allocation(f,k)!='source':continue
            if pool=='extend' and k>=5 and int(sha(raw(canon(f)))[:8],16)%3:continue
            for t in traces(dataforms(f)):
                schedule=np.zeros(top-1,np.int32);schedule[:len(t)]=t
                items.append([i,len(t),*schedule.tolist()])
        out[k]=np.array(items)
    return out
def static_maps():
    table=np.full((SIZE,SIZE,5),-1,np.int32)
    for i,a in enumerate(ATOMS):
        if isinstance(a,int):table[a,a,0]=i
        else:
            t,b,c=a;table[b,c,t+1]=i
            if t!=2:table[c,b,t+1]=i
    mapping=np.array([(j,j,0)if isinstance(j,int)else(j[1],j[2],j[0]+1) for j in ATOMS])
    return table,mapping
MAP,TO=static_maps()
def synth(r,b,n,top=4,role='source',wide=False):
    bank=spec(top,role)
    sizes=r.integers(3,top+1,b)
    schedules=np.zeros((b,top-1),np.int32);lens=np.empty(b,np.int32)
    for size,examples in bank.items():
        loc=np.where(sizes==size)[0]
        features=examples[r.integers(0,len(examples),len(loc))]
        schedules[loc]=features[:,2:]
        lens[loc]=features[:,1]
    idx=np.arange(b)
    order=np.argsort(r.random((b,SIZE)),axis=1)
    pos=(r.random(b)*(lens-1)).astype(np.int32)
    x=r.integers(0,8,(b,SIZE,n),dtype=np.int32)
    if wide:
        mix=r.random((b,1,n))<.4
        x=np.where(mix,r.choice(np.array([0,0,1,2,4,5,7,7],np.int32),x.shape),x)
    vals=all_atoms(x)
    base=idx[:,None]
    orig=np.where(schedules>=FAN,schedules-FAN,schedules//4)
    a,c,t=np.moveaxis(TO[orig],-1,0)
    ids=MAP[order[base,a],order[base,c],t]
    assert ids.min()>=0
    values=vals[base,ids]
    result=values[idx,lens-1]
    for j in range(top-3,-1,-1):
        atom=values[:,j]
        op=schedules[:,j,None]%4
        z=np.where(op==0,atom+result,np.where(op==1,atom*result,np.where(op==2,np.maximum(atom-result,0),np.maximum(result-atom,0))))
        result=np.where(lens[:,None]>j+1,z,result)
    lo=result.copy();hi=result.copy()
    mask=np.zeros(b,np.int64)
    for j in range(top-3):
        atom=values[:,j]
        k=np.where(pos>j)[0]
        mask[k]|=BIT[ids[k,j]]
        for t in range(4):
            k=np.where((pos>j)&(schedules[:,j]%4==t))[0]
            lo[k],hi[k]=inverse(lo[k],hi[k],atom[k],t)
    assert (lo<=hi).all()
    targets=ids[idx,pos].astype(np.int64)*4+schedules[idx,pos]%4
    return x,lo,hi,mask,targets
def check_math():
    a=np.arange(0,15)
    sieve=0
    for t in range(4):
        for x in range(16):
            for y in range(16):
                for z in (y,y+1,y+7,LARGE):
                    l,h=inverse(y,z,x,t)
                    v=apply(t,x,a)
                    assert ((v>=y)&(v<=z)==((l<=a)&(a<=h))).all()
                    sieve+=len(a)
    for k in range(3,7):
        good=0
        for i,f in enumerate(forms(k)):
            tree=dataforms(f)
            for tr in traces(tree):
                rebuilt=assemble(tr)
                def anonymize(g):
                    return 'v' if isinstance(g,int)else(g[0],anonymize(g[1]),anonymize(g[2]))
                assert canon(f)==canon(anonymize(rebuilt))
            good+=int(bool(traces(tree)))
        print(k,len(forms(k)),good,len(spec(4).get(k,[])))
    print('interval checks',sieve)
    for k in (3,4,5):
        x,l,h,v,y=synth(np.random.default_rng(k+771),512,16,k,'source'if k<5 else'extend')
        assert not (BIT[y//4]&v).any()
if __name__=='__main__':check_math()
