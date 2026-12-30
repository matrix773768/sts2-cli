"""Isolated stdin worker. Only shallow queries and purchased sources are accepted."""
import subprocess,sys,orjson
import numpy as np
def pack(x):
    return orjson.dumps(x,option=orjson.OPT_SERIALIZE_NUMPY)+b'\n'
def receive():
    x=sys.stdin.buffer.readline()
    return orjson.loads(x) if x else None
def send(v):
    sys.stdout.buffer.write(pack(v));sys.stdout.buffer.flush()
def net(x,w):
    a,b,c,d,e,f=w
    z=np.maximum(0,x@a.T+b)
    return np.maximum(0,z@c.T+d)@e.T+f
def alter(s,mode):
    if not s:return s
    if mode=='rot':
        return [dict(a,deep=a['base']+(b['deep']-b['base']),bills=[x-a['deep']+a['base']+(b['deep']-b['base']) for x in a['bills']])
                for a,b in zip(s,s[1:]+s[:1])]
    if mode=='act':
        u=[]
        for a in s:
            y=a['bills'][1:]+a['bills'][:1]
            u.append(dict(a,bills=y,chosen=min(range(len(y)),key=y.__getitem__)))
        return u
    return s
def run(p,models,pairs,stress):
    n=0;first=[];gap=[];offset=[];fit=[];dy=[];has=[];targets=[];counts=[]
    for s,t in pairs:
        for z in s+t:
            assert set(z)==({'base','via','menu','first','pub'}|({'chosen','bills','deep'} if 'chosen'in z else set()))
            assert set(z['pub'])=={'x','h'}
        assert not any('deep'in z for z in t)
        assert all('bills'in z and len(z['bills'])==len(z['menu']) for z in s)
        d=sum(z['deep']-z['base']for z in s)/max(1,len(s))
        b=sum(z['base']for z in s)/max(1,len(s))
        counts.append(len(t))
        for z in t:
            targets.append(z)
            has.append(bool(s))
            first.append(n+z['first']);offset.append(n)
            for m in z['menu']:gap.append(m[2]-z['base'])
            n+=len(z['menu'])
            fit.append(d+.5*(b-z['base'])if s else 0.)
            dy.append(d)
    if not n:return [{}for _ in pairs]
    def feat(mode):
        p.stdin.write(pack([[alter(s,mode),t]for s,t in pairs]));p.stdin.flush()
        x=np.asarray(orjson.loads(p.stdout.readline()),np.float32)
        assert x.shape==(n,68)
        return x
    x=feat('raw')
    alt={z:feat(z)for z in ('rot','act')}if stress else {}
    price=np.asarray([a['base']for a in targets])
    base=np.asarray(fit)
    gap=np.array(gap);mask=np.array(has)
    init=[a['first']for a in targets]
    store={}
    def put(k,correction,action):
        store[k]=[np.maximum(-price,correction).tolist(),action]
    for name,d in [('V0',np.zeros_like(base)),('mean',np.array(dy)),('fit',base)]:put(name,d,init)
    def choose(v):
        d=v[:,1].astype(float);d[first]=0.
        c=gap+d
        return [int(c[i:j].argmin())for i,j in zip(offset,offset[1:]+[len(c)])]
    static={}
    for name,mods in models.items():
        plans=[(name,x)]
        if stress and name=='V3':plans+=[('rot3',alt['rot']),('mask3',x)]
        if stress and name in ('V4','V4D'):plans+=[('shuffle'+name,alt['act']),('mask'+name,x)]
        for label,xxx in plans:
            predictions=[]
            for width,seed,w in mods:
                z=xxx.copy();z[:,width:]=0
                if name=='nomap':z[:,38:45]=0;z[:,46:49]=0
                if label.startswith('mask'):z[:,38 if name=='V3'else 51:]=0
                v=net(z,w)*10.
                if name=='V1':static[seed]=v.copy()
                else:
                    v[first,0]+=base
                    if not all(has):
                        inactive=~np.repeat(mask,np.diff(offset+[len(v)]))
                        v[inactive]=static[seed][inactive]
                predictions.append(v)
                if label==name and stress:
                    put(name+'_'+str(seed),v[first,0],choose(v)if name!='noaux'else init)
            v=sum(predictions)/len(predictions)
            act=choose(v)if name!='noaux'else init
            put(label,v[first,0],act)
    out=[];i=0
    for a in counts:
        out.append({m:[v[i:i+a],u[i:i+a]]for m,(v,u)in store.items()}if a else {})
        i+=a
    return out
def worker():
    config=receive()
    models={}
    for m in config['nets']:
        models.setdefault(m['name'],[]).append((m['n'],m['seed'],[np.array(w,np.float32)for w in m['weights']]))
    with subprocess.Popen([config['exe']],stdin=-1,stdout=-1)as p:
        while True:
            data=receive()
            if data is None:break
            send(run(p,models,*data))
        p.stdin.close();assert p.wait()==0
if __name__=='__main__':worker()
