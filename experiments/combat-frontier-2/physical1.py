"""Full decision-segment validation with OP3/4 physical counts, independent of planning utilities."""
from trial import *
from review_t import engine,entry,coords,physical
def inspect(i,a,m,limit):
    ready()
    def word(s):return op.word(int(''.join('%x'%'_s_b_deh_i_p_rfV'.index(k) for k in s),16))
    def hand(s):
        v=tuple(s.count(k)for k in op.LET)
        assert sum(v)==len(s)
        return v
    p=W/f'sread-{i}-{a}-{m}.csv';out=p.with_suffix('.physical')
    if out.exists():
        assert read(out)['sha']==digest(p)
        return read(out)['parts']
    op=engine(i)
    raw=execute('dev2','flow',i,a,limit,12,2,m,p)
    parts=[]
    all_roots=roots(i,a);numerical=0;mass=0
    for (hp,rows1),r in zip(itertools.groupby(csv.reader(raw.splitlines()),lambda r:int(r[2])),all_roots,strict=True):
        assert hp==int(r['root'].split('.')[1])
        pending={};weights=collections.Counter();seen=0;err=0.;pay=F(0);dead=F(0);nsteps=0;last=0
        def add(t,s,p):
            k=(t,*coords(s))
            assert pending.setdefault(k,s)==s
            weights[k]+=p
        def deal(t,g,b,p):
            openings,den=physical(op,a,g,b)
            assert sum(k for k,_ in openings)==den
            for k,s in openings:add(t,s,p*k/den)
        deal(1,entry(i,a,hp,op),op.deck(a),F(1))
        for kind,name,_,*x in rows1:
            assert name==m
            if kind=='FLOW':
                tail=sum(weights.values(),F())
                assert int(x[4])==seen and tail+dead==1 and all(t[0]==limit+1 for t in pending)
                ep=abs(float(x[0])-float(pay))
                assert ep<1e-8 and err<1e-11 and abs(float(tail)-float(x[1]))<1e-12
                numerical+=float(F(r['weight'])*pay);mass+=float(F(r['weight'])*tail)
                parts.append(dict(i=i,a=a,m=m,hp=hp,n=seen,horizon=limit,last=last,primitives=nsteps,
                    J_prefix=str(pay),remaining=str(tail),error=ep,error_p=err,ref=r['lower']))
                continue
            assert kind=='STEP'and int(x[1])==i
            t=int(x[0]);last=max(last,t)
            k=(t,*map(int,x[2:9]),*hand(x[9]),*hand(x[10]),*map(int,x[11:13]))
            st=pending.pop(k);v=weights.pop(k)
            err=max(err,abs(float(v)-float(x[13])))
            seq=word(x[14])
            fee,ns,n,l=op.boundary(a,*st,seq)
            assert fee==int(x[16])and l==len(seq)and v>0
            seen+=1;nsteps+=l;pay+=fee*v
            if not ns:dead+=v
            else:
                assert sum(o[-1]for o in ns)==n
                for nxt,g,b,h,e,d,w in ns:
                    if nxt:deal(t+1,g,b,v*w/n)
                    else:add(t,(g,h,b,e,d),v*w/n)
            if seen%50000==0:ready(False)
    [rec]=[r for r in rows(D/'TRANSFER.csv')if int(r['i'])==i and int(r['a'])==a and r['name']==m and r['h']=='12']
    assert abs(float(rec['J'])-numerical)<1e-8 and abs(float(rec['mass'])-mass)<1e-11
    assert len(parts)==len(all_roots)
    print(i,a,m,len(parts),sum(x['n']for x in parts),numerical,mass,flush=True)
    dump(out,dict(i=i,a=a,m=m,sha=digest(p),parts=parts))
    return parts
def routine():
    data=rows(D/'TRANSFER.csv')
    tests=[(int(r['i']),int(r['a']),r['name'],int(r['depth']))for r in data if r['h']=='12'and r['name']in ('F21','U21')]
    assert len(tests)==50
    values=[]
    for i,a,m,d in sorted(tests,key=lambda q:(q[2]!='F21',q[0]==4,q[0],q[1])):
        if not (W/f'sread-{i}-{a}-{m}.physical').is_file():
            ret=subprocess.run([sys.executable,'-B',__file__,str(i),str(a),m,str(d)])
            assert not ret.returncode
        values+=inspect(i,a,m,d)
    save(D/'PHYSICAL1.csv',values)
if __name__=='__main__':
    if len(sys.argv)==1:routine()
    else:inspect(int(sys.argv[1]),int(sys.argv[2]),sys.argv[3],int(sys.argv[4]))
