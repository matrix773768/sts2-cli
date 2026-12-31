"""Re-integrate both deployed candidate policies at every new HP pair, as rational numbers.
No cost comparison uses this procedure. Only public observations enter the actors.
"""
from resume import *
from duolive import op
from physical2 import compact
from trial import peak
ROOT=W/'physical'
def test(a,hp,exe,method,opt,record):
    safe()
    key=ROOT/f'{a}-{hp.replace(".","_")}-{method}'
    done=key.with_suffix('.ok');log=key.with_suffix('.gz')
    if done.is_file():
        proof=read(done)
        assert digest(log)==proof['sha'] and proof['a']==a and proof['hp']==hp and proof['method']==method
        return proof
    exe=A/(exe+'.exe')
    assert digest(exe)==read(OLD/'LOCK-SEA.json')['sha256'][exe.relative_to(R.parent).as_posix()]
    [g0]=[x for x in op.roots(19)if f'{x[1]}.{x[2]}'==hp]
    process=subprocess.Popen([exe,'flow','8',str(a),hp,'24','13','2',method],stdout=-1)
    prob={};dist={};end=F(0);loss=F(0);error=0.;last=0;seen=0;hits=0
    def add(t,g,h,b,e,d,mass):
        k=compact(t,g,h,b,e,d)
        assert prob.setdefault(k,(g,h,b,e,d))==(g,h,b,e,d)
        dist[k]=dist.get(k,0)+mass
    def deal(t,g,b,mass):
        states,den=op.draws(a,g[-1],b)
        assert sum(w for h,r,w in states)==den
        for h,r,w in states:add(t,g,h,r,3,0,mass*w/den)
    deal(0,g0,op.deck(a),F(1))
    total=None
    try:
        with gzip.open(log,'xb',compresslevel=1)as f:
            for line in process.stdout:
                f.write(line)
                tag,actor,x,y,*r=line.decode().strip().split(',')
                assert actor==method and x+'.'+y==hp
                if tag=='COUNTS':continue
                if tag=='SCORE':
                    assert total is None and int(r[2])==seen and float(r[1])==0
                    total=float(r[0]);continue
                assert tag=='PAIR' and total is None
                k=(*map(int,r[:8]),r[8],r[9],*map(int,r[10:12]));t=k[0]
                st=prob.pop(k);mass=dist.pop(k)
                error=max(error,abs(float(mass)-float(r[12])))
                word=op.word(r[13])
                paid,outs,den,length=op.boundary(a,*st,word)
                assert paid==int(r[14]) and length==len(word) and mass>0
                loss+=paid*mass;seen+=1;last=max(last,t)
                if not seen%25000:
                    safe(False)
                    assert peak(process)<5.5e9
                if not outs:end+=mass;continue
                assert sum(item[-1]for item in outs)==den
                for change,g,b,h,e,d,w in outs:
                    if change:deal(t+1,g,b,mass*w/den)
                    else:add(t,g,h,b,e,d,mass*w/den);hits+=1
    finally:
        process.stdout.close();rc=process.wait()
    assert not rc and end==1 and not prob and not dist and loss>=opt
    err=max(abs(float(loss)-total),abs(float(loss)-record))
    assert err<1.e-8 and error<1.e-11
    proof=dict(a=a,hp=hp,method=method,n=seen,draw_edges=hits,maxturn=last+1,cost=str(loss),opt=str(opt),
               regret=str(loss-opt),R=float(loss-opt),err=err,err_p=error,sha=digest(log))
    dump(done,proof)
    return proof
def report():
    q=[read(p)for p in sorted(ROOT.glob('*.ok'))]
    assert len(q)==504
    save(DOC/'SEAPUNK-PROOF.csv',q)
    for method in ('D21','A21'):
        t=[v for v in q if v['method']==method]
        assert len(t)==len({(v['a'],v['hp'])for v in t})==252
        print(method,sum(x['n']for x in t),sum(x['draw_edges']for x in t),float(mean(F(x['regret'])for x in t)),max(x['err']for x in t),max(x['err_p']for x in t))
def run(lane,total):
    src=rows(OLD/'SEA-ROOTS.csv')
    hist={(int(x['a']),x['hp'],x['engine'],x['method']):float(x['J'])for x in rows(A/'seapunk/flow.csv')}
    ROOT.mkdir(exist_ok=True)
    for j,r in enumerate(src):
        a=int(r['a']);hp=r['hp']
        if j%total!=lane:continue
        if now()>=HAND:return
        for k,m in [('duo2','D21'),('grid3','A21')]:
            test(a,hp,k,m,F(r['value']),hist[a,hp,k,m])
        if not (j//total)%5:print('proof',j,a,hp,now(),flush=True)
if __name__=='__main__':
    if len(sys.argv)==1:report()
    else:run(*map(int,sys.argv[1:]))
