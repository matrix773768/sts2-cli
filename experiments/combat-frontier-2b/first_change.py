"""Pair physical trajectories at their first different information-boundary commitment."""
from swap import loadq,result
from prices import word4
from staged_live import *
CASES=[('H1','D21'),('V4','D21'),('N32','A21'),('P32','A21'),('N32','D21'),('P32','D21')]
FIRST=S/'first'
def instate():
    check_stage()
    add=[DOC/'FIRST.md',DOC/'STAGED-LIVE-TOTAL.csv',DOC/'REPLAN-LIVE-21-TOTAL.csv',DOC/'LOCK-ORDER.json']
    add+=[result(a).with_suffix('.ok')for a in BATCH]
    for folder in [LIVE,phys.LIVE]:add+=list(folder.glob('checked-*.csv'))
    stamp('LOCK-FIRST',dict(items=CASES,cells=BATCH,n=360,contract='FIRST.md'),add)
def compare(a):
    check_stage()
    FIRST.mkdir(exist_ok=True)
    target=FIRST/f'{a}.gz'
    if target.with_suffix('.ok').exists():
        assert digest(target)==read(target.with_suffix('.ok'))['sha']
        return
    h,values=loadq(a)
    starts=collections.defaultdict(list)
    for s,m,idx,z,off,key,u,p,dead,options,f in h['events']:
        if m in ('A21','D21'):
            assert len(starts[s,m])==idx
            starts[s,m].append((key,u))
    out=[];t=time.perf_counter()
    with closing(op.Lab())as lab:
        for k in range(6):
            inputs=[phys.file(a,k),LIVE/f'play-{a}-{k}.gz',path('pass',k,a)]
            assert all(digest(p)==read(p.with_suffix('.ok'))['sha']for p in inputs)
            for (s,w,y),(s0,w0,r),(s1,w1,c)in zip(*map(unpack,inputs),strict=True):
                assert s==s0==s1 and w==w0==w1==op.seed(s,19,a)
                for m,b in CASES:
                    x=(r if m in r else y)[m]
                    prior=starts[s,b];changed=None;hist=None
                    for idx,(key,old)in enumerate(prior):
                        if hist is None:
                            f=lab(seed=w,init=True,actions=x['tape'])
                            ct=collections.Counter();_,loss,hist=op.replay(w,f,ct)
                            assert ct['win']==x['win']and x['loss']==loss and x['history']==op.sha(op.raw(hist))
                        off,st,word,paid=hist[idx];z,orig,tleft,V0,best,menu=values[key]
                        assert st==orig
                        new=word4(word)
                        if old==new:continue
                        assert new in menu and old in menu and paid==menu[new][0]
                        c0,p0=menu[old];c1,p1=menu[new]
                        assert p0>=V0 and p1>=V0
                        changed=dict(index=idx,at=off,turn=z+1,key=key,hand=st[1],bag=st[2],hp=st[0][1:3],energy=st[3],
                            prior=op.word(old),chosen=op.word(new),best=op.word(best),paid=c1,basepaid=c0,
                            V=float(V0),Q=float(p1),baseQ=float(p0),gain=float(p0-p1),after=float((p0-c0)-(p1-c1)),
                            now=c0-c1,fix=int(p0>V0 and p1==V0),spoil=int(p0==V0 and p1>V0))
                        break
                    if not changed:assert len(hist)==len(prior)and x['hp']==c[b+'_hp']and x['win']==c[b+'_win']
                    out.append(dict(a=a,s=s,m=m,b=b,delta=x['hp']-c[b+'_hp'],net=x['win']-c[b+'_win'],
                        settled=x['hp'],**(changed or dict(gain=0.,fix=0,spoil=0,now=0,after=0.))))
    assert len(out)==360*len(CASES)
    pack(target,out,t)
    print(a,len(out),sum('key'in r for r in out),now(),flush=True)
def report():
    raw=[]
    for a in BATCH:
        file=FIRST/f'{a}.gz';assert read(file.with_suffix('.ok'))['sha']==digest(file)
        raw+=unpack(file)
    selected=[];out=[]
    for m,b in CASES:
        group=[q for q in raw if q['m']==m and q['b']==b]
        assert len(group)==7560
        for cat,z in [('all',group),('flip',[q for q in group if q['net']]),('reveals',[q for q in group if
            any(q[k][-1][0]in 'PR'for k in ('prior','chosen')if k in q)])]:
            assert z
            g=[q['gain']for q in z]
            out.append(dict(m=m,b=b,group=cat,n=len(z),changes=sum('key'in q for q in z),better=sum(t>0 for t in g),worse=sum(t<0 for t in g),
                fix=sum(q['fix']for q in z),spoil=sum(q['spoil']for q in z),
                helped=sum(max(0,t)for t in g)/len(z),hurt=sum(max(0,-t)for t in g)/len(z),effect=mean(g),
                actual=mean(q['delta']for q in z),net=sum(q['net']for q in z),worst=min(g),best=max(g)))
        cases=[q for q in group if q['net']]
        cases+=[op0(group,key=lambda q:q[field])for field in ['gain','delta']for op0 in (min,max)]
        for q in cases:
            if q not in selected:selected.append(q)
    save(DOC/'FIRST-TOTAL.csv',out);save(DOC/'FIRST-CASES.csv',selected)
    print([(v['m'],v['b'],v['effect'],v['net'])for v in out[::3]])
if __name__=='__main__':
    if sys.argv[1]=='lock':instate()
    if sys.argv[1]=='run':
        lane,n=map(int,sys.argv[2:])
        for a in BATCH[lane::n]:
            if now()>=HAND:break
            compare(a)
    if sys.argv[1]=='report':report()
