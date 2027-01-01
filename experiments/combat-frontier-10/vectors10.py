from lab10 import *
from encode_f10 import *
def read(root):
    z=get(W/'features'/(root['root']+'.gz'))
    assert sig(z)==root['input'] and sig(z['public']['board'])==root['base'] and z['words']==root['words']
    return z
def vec(root):
    t=time.perf_counter_ns();x=read(root)
    before=time.perf_counter_ns();a,b=encode(x)
    cost=time.perf_counter_ns()-before
    p=list(range(len(root['words'])))[::-1]
    y={k:x[k]for k in ('public',)}
    for k in ('words','known'):y[k]=[x[k][i]for i in p]
    for k in ('columns','flows'):y[k]=[[r[i]for i in p]for r in x[k]]
    a1,b1=encode(y)
    assert np.array_equal(a1,a[p])and np.array_equal(b1,b[p])
    return np.concatenate((a,b),1),cost
def prepare(name):
    v=get(W/(name+'.gz'));result=[];ns=[];trials=[]
    for r in v:
        a,t=vec(r);ns.append(t);result.append(a)
        if r.get('cost')!=None:trials.append(r['cost'])
    data=np.concatenate(result)
    s=io.BytesIO();np.save(s,data,allow_pickle=False)
    p=W/'tensor'/(name+'.npy');put(p,s.getvalue())
    info=dict(stage=name,roots=len(v),donors=len(set(r['donor']for r in v)),hash=digest(p),plan=digest(W/(name+'.gz')),rows=len(data),
        version=VERSION,total=sum(ns)/1e9,planning=sum(trials)/1e9,columns=len(data[0]),multi=sum(r['multiple']for r in v),
        reveal=sum(r['reveal']for r in v),growth=sum(r['growth']for r in v),potion=sum(r['potion']for r in v))
    print(info);log(H/('encoded'+name+'.json'),info)
def load(name):
    p=W/'tensor'/(name+'.npy')
    m=get(H/('encoded'+name+'.json'))
    assert m['hash']==digest(p) and m['plan']==digest(W/(name+'.gz')) and m['version']==VERSION
    roots=get(W/(name+'.gz'));x=np.load(p,allow_pickle=False)
    return roots,np.split(x,np.cumsum([r['n']for r in roots])[:-1])
if __name__=='__main__':
    for k in sys.argv[1:]:prepare(k)
