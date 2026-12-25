from graph4 import *
class Writer(DP):
    def __init__(self,tag,path):
        self.p=subprocess.Popen([K/f'build/{tag}/dp.exe',path],stdin=-1,stdout=-1)
    def emit(self,a,t,g,b,h=None,e=3,d=0):
        x=[4,a,t,*g,*b]
        if h is not None:x.extend([*h,e,d,0])
        self.p.stdin.write((' '.join(map(str,x))+'\n').encode());self.p.stdin.flush()
        return int(self.p.stdout.readline())
class Forced(Both):
    def __init__(self,a,t,path):
        self.a=a;self.t=t;self.new=True
        self.p=subprocess.Popen([K/'build'/('u'+btag(a,t)[1:])/'dp.exe',path],stdin=-1,stdout=-1)
def readseq(b):
    assert len(b)%36==0
    return {b[j:j+34]:int.from_bytes(b[j+34:j+36],'little')for j in range(0,len(b),36)}
def validate(path,i,a,t,values,lab):
    b=Forced(a,t,path);st=tick(b.p)
    for g in roots(i):
        k=rid(g)
        if k not in values:continue
        v,m,stats=b.go(g,deck(a))
        assert v==[values[k]]*2,(v,values[k])
    y=elapsed(st,b.p);b.close()
    q=path.read_bytes();z=readseq(q)
    assert len(z)*36==len(q)
    def solve(t,g,b,h,e,d):
        p=word(z[bytes([t,*g,*b,*h,e,d])])
        return p,boundary(a,g,h,b,e,d,p)[0],None
    plays=[]
    for s,j,k,h in read(K/'design.json')['witness']:
        if i!=j or k not in values:continue
        n=seed(s,i,a)
        v,tape,parts=execute(lab,i,a,n,solve,t)
        c=Counter();g,l,H=replay(n,v,c)
        assert rid(g)==k and (c['death']or c['win']and l==sum(r[1]for r in parts))
        assert lab(seed=n,init=True,actions=tape)==v
        plays.append(dict(seed=n,k=k,tape=tape,parts=parts,c=c,loss=l,digest=sha(raw(v))))
    assert len(plays)==len(values)
    return dict(graph_file=path.relative_to(K).as_posix(),graph_hash=sha(q),count=len(z),audit=y,stats=stats,witness=plays)
def make_binary(i,a):
    y=loadpath(i,a)[-1];t=y['t']
    assert (curve(i,a)/'stop.json').exists() and not gap(y)
    path=K/f'policy/{cell(i,a)}-{time.time_ns()}.bin'
    guard(6e9);path.parent.mkdir(exist_ok=True)
    tag='w'+ctag(a,t)[1:];z=Writer(tag,path);lab=Lab()
    result=layer(z,i,a,t)
    assert all(v[:2]==result['v'][k][:2]for k,v in y['v'].items())
    st=tick(z.p)
    for g in roots(i):total=z.emit(a,t,g,deck(a))
    cost=elapsed(st,z.p)
    if a in g2 and not records(i,a).exists():
        put(records(i,a),labels(i,a,t,z,lab))
    z.close()
    values={k:v[1]for k,v in y['v'].items()}
    r=validate(path,i,a,t,values,lab);lab.close()
    put(proof(i,a),dict(i=i,a=a,t=t,roots=values,parent=sha(raw(y)),regenerated=result,engine=tag,deals=total-r['count'],cost=cost,**r))
    print('proof',cell(i,a),t,total,r['count'],round(result['wall']/1e9,1),round(cost['wall']/1e9,1),round(r['audit']['wall']/1e9,1),round(max(cost['peak'],r['audit']['peak'])/1e6),round(avail()/1e6),now(),flush=True)
def queue(j,m):
    wait=0
    while True:
        todo=[]
        for i,a in cases():
            if i not in (7,19) or (i+a)%m!=j or proof(i,a).exists():continue
            if (curve(i,a)/'stop.json').exists():
                y=loadpath(i,a)[-1]
                if not gap(y):todo.append((a not in g2,y['stats'][9],i,a,y))
        if not todo:
            wait+=1
            if wait>20:return
            time.sleep(12);continue
        wait=0
        _,n,i,a,y=min(todo)
        if avail()<2e9+n*(int(ctag(a,y['t'])[1:])*24+290):time.sleep(12);continue
        print('start',cell(i,a),round(avail()/1e6),now(),flush=True)
        make_binary(i,a);gc.collect()
if __name__=='__main__':
    if sys.argv[1]=='one':make_binary(*map(int,sys.argv[2:]))
    else:queue(*map(int,sys.argv[1:]))
