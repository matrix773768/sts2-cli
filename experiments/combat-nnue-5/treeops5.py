from make5 import *
from contextlib import contextmanager
def models(names):
    paths=[]
    for n in names:
        v=OUT/'weights'/n/'model.bin'
        assert digest(v)==get(v.parent/'meta.json')['sha']
        paths.append(str(v))
    return os.pathsep.join(paths)
def cfg(model=0,budget=58,flags=0):
    return [40,3+model*100,7,4,int(round(budget*1000)),0,60000,flags]
@contextmanager
def tree(tag,names):
    f=OUT/f'jobs/tree-{time.time_ns()}.txt'
    with f.open('xb')as dst:
        p=subprocess.Popen([executable(tag),G1],env=dict(os.environ,MODELS_N5=models(names)),stdin=-1,stdout=-1,stderr=dst)
        try:
            p.errors5=f
            yield p
        finally:
            if p.poll()is None:p.stdin.close()
            if p.wait():print(f.read_text('utf8','replace')[-440:])
def request5(p,r,cmd,args):
    q=line([cmd,*r['code'],*r['state'],*args])
    t=time.perf_counter_ns()
    p.stdin.write(q);p.stdin.flush();d=defaultdict(list)
    while True:
        u=p.stdout.readline()
        if u.startswith(b'Z '):
            d['wall']=time.perf_counter_ns()-t;d['ns']=int(u[2:]);return dict(d)
        if not u:raise ValueError('closed '+str(p.errors5))
        a,*v=u.split()
        d[a.decode()].append(list(map(int,v)))
def compare(p,r,model,budget,ref,kn,alt=0,s=None):
    return request5(p,r,'compare5',[*cfg(model,budget,128),ref,kn,alt,*(s if s is not None else r['state'])])
def play(p,r,model,budget,key):
    w=request5(p,r,'fight5',[*cfg(model,budget),key,0,0])
    assert sum(a[3]for a in w.get('T',[]))==w['B'][0][0]
    return w
def smoke(tag):
    with tree(tag,['a51'])as p:
        for i in [k for k in candidates5('tune')if data5()[k]['room']=='Normal'][:6]:
            r=data5()[i]
            x=compare(p,r,0,58,132,6,5)
            y=compare(p,r,5,58,132,6)
            assert all(a[1:4]==b[1:4] and a[6]==b[4]for a,b in zip(x['Q'],y['Q']))
            v=play(p,r,0,58,123)
            w=play(p,r,5,58,123)
            old=request5(p,r,'grove',[*cfg(),123,0])
            assert v['B'][0][:3]==old['B'][0]
            print(i,len(x['Q']),x['T'][0][4],y['T'][0][4],v['B'][0][:2],w['B'][0][:2],round(v['wall']/1e6),round(w['wall']/1e6),flush=True)
            save(f'smoke/{tag}/{i}.gz',dict(x=x,y=y,old=old,v=v,w=w))
if __name__=='__main__':smoke(sys.argv[1])
