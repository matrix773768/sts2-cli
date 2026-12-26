"""A restricted one-turn control study. No full-combat optimality claim."""
from trinity5 import *
from fractions import Fraction as F
import mathbuild
def compile_scan(tag):
    origin=mathbuild.generate
    def build(n,modules):
        return origin(n,modules).replace('if cmd=="floor"', 'if cmd=="short"{return horizon(game,s,&mut x)}\n    if cmd=="floor"')
    mathbuild.generate=build
    mathbuild.build(tag,16,[*mathbuild.MODULES,'horizon5.rs'])

def before(run):
    return J/f'generated/short/{run}'
def measure(m,g,s,cap):
    start=stamp(m)
    q=m.call(g,'short',s,cap)
    z=stamp(m)
    record=dict(wall=z[0]-start[0],cpu=z[1]-start[1],peak=z[2],cap=cap)
    if q[0]=='stop':
        return dict(record,reason=q[1])
    a,b,act,n,edges,ns,dur,states=map(int,q[:8])
    assert len(q[8:])==states*(m.width+3)
    route=[q[i:i+m.width+3]for i in range(8,len(q),m.width+3)]
    return dict(record,states=states,value=str(F(a,b)),pick=act,nodes=n,edges=edges,search=ns,verified=dur,plan=route)
def after_drink(ver,tag):
    def course():
        p=Probe('g3');m=Machine(ver);t=stamp(m)
        try:
            def decide(g,s,m,v,k):
                if k==0:proof.update(measure(m,g,s,600000))
                if branch[0]:
                    paths={tuple(map(int,x[:-3])):int(x[-3])for x in proof['plan']}
                    a=paths[s];d=dict(v=proof['value'])
                    if a==0:branch[0]=False
                    return a,d
                return wider(g,s,m,v,k)
            branch=[True];proof={}
            a=after(p,m,prefix(32570),decide,'all');b=stamp(m)
            return dict(run=a,measurement=dict(cpu=b[1]-t[1],wall=b[0]-t[0],peak=b[2]),proof=proof)
        finally:p.close();m.close()
    u=course();v=course()
    assert strip(u['run']['session'])==strip(v['run']['session'])
    assert u['proof']['plan']==v['proof']['plan']
    for item in ('public','root','revealed','ignore'):assert u['run'][item]==v['run'][item]
    store(before(tag)/'execution.gz',dict(ver=ver,at=now(),first=u,second=v))
    print(ver,tag,u['proof']['value'],u['run']['revealed'],u['run']['session']['loss'],u['run']['session']['dead'],now(),flush=True)

def define(ver,tag,test):
    assert not read(J/f'generated/triples/{test}.json')['bad']
    assert (before(tag)/'execution.gz').exists()
    x=base();cases={}
    for mode in ('bare','one','all'):
        counts=Counter()
        for names in cross():
            f=branch(x,names,mode);g=Game(f);z=signature(g)
            u=cases.setdefault(z,dict(example=names,mode=mode,counts=Counter(),inputs=sha(raw([g.code,list(map(str,g.init))]))))
            u['counts'][mode]+=1;counts[len(mask(names,mode))]+=1
        print(mode,counts,len(cases),flush=True)
    store(before(tag)/'plan.gz',dict(engine=ver,meta=hashfile(J/f'build/{ver}/meta.json'),at=now(),cases=cases,
        source=hashfile(HOME/'acidshort5.py'),summary='first turn only, ordered card-type product, policy class conditions on names after release',check=test))
def scan(tag,start,n,seconds):
    out=before(tag)
    plan=read(out/'plan.gz');ver=plan['engine']
    assert plan['meta']==hashfile(J/f'build/{ver}/meta.json')
    until=time.monotonic()+seconds
    m=Machine(ver);x=base()
    trials=sorted(plan['cases'])
    for ix in range(start,len(trials),n):
        key=trials[ix];r=plan['cases'][key];dest=out/f'rows/{key}.gz'
        if dest.exists():continue
        if ix//n%100==0:print(ix,len(trials),now(),flush=True)
        while ram()[1]<6800000000 and time.monotonic()<until:time.sleep(10)
        if left()<3600 or time.monotonic()>=until:break
        g=Game(branch(x,r['example'],r['mode']));assert key==signature(g)
        try:
            rec=measure(m,g,g.init,390000)
            if 'value'in rec and (ix%71==0 or r['mode']!='all'):
                a,b,c=g.units(1)
                assert (b*c**a*1000000).bit_length()<1024
                t=stamp(m)
                d=m.call(g,'inspect',g.init,1,a,b,c,340000,340000,0,'-');z=stamp(m)
                rec['review']=dict(time=z[0]-t[0],peak=z[2],summary=d)
                if d[0]!='stop':
                    assert F(int(d[0],16),int(d[1],16))==F(rec['value'])
            store(dest,dict(row=r,key=key,at=now(),rec=rec))
        except (ValueError,AssertionError,RuntimeError,OverflowError,IndexError,EOFError,KeyError)as e:
            store(out/f'failed/{key}.json',dict(row=r,at=now(),error=traceback.format_exc()[-1000:]))
            raise
    m.close()
def smoke(ver,limit):
    m=Machine(ver);x=base()
    samples=list(cross())
    random.Random(384931).shuffle(samples)
    t=time.monotonic();counter=Counter()
    for i,names in enumerate(samples[:limit]):
        g=Game(branch(x,names,'all'))
        a=measure(m,g,g.init,200000)
        counter[a.get('reason','checked')]+=1
        if i%40==0:print(i,counter,time.monotonic()-t,a.get('nodes'),names,now(),flush=True)
    print('done',counter,time.monotonic()-t,flush=True)
    m.close()
if __name__=='__main__':
    cmd=sys.argv[1];vals=sys.argv[2:]
    if cmd=='build':compile_scan(*vals)
    if cmd=='live':after_drink(*vals)
    if cmd=='plan':define(*vals)
    if cmd=='pilot':smoke(vals[0],int(vals[1]))
    if cmd=='run':scan(vals[0],*map(int,vals[1:]))
