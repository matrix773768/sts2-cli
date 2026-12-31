"""Cost curve for more unadjusted simulations. Real branches are always weighted exactly."""
from cash import *
MORE=[MC.replace('_4_',f'_{k}_')for k in (12,32,66)]
SEQ=[V,H,MC]+MORE
TARGET=DIR/'more'
GROUPS={'till':['D21',V,H],'recast':['A21','N32']}
def register():
    assert len(set(SEQ))==6
    add=[X/'cash.py',X/'tally.rs',DOC/'TALLY-PILOT.csv',DOC/'TAILS.md',DOC/'BUDGET.md',DOC/'LOCK-FOLLOW.json',
        Z/'online.exe',DOC/'REPLAN-ROOT.csv',DOC/'STAGED-ROOT.csv']+[DIR/(m+'.exe')for m in GROUPS]
    stamp('LOCK-BUDGET',dict(cells=BATCH,extra=MORE,bench=SEQ,paired=4,risk=GROUPS),add)
def config():
    lock=read(DOC/'LOCK-BUDGET.json')
    assert lock['plan']['extra']==MORE
    for p in [Z/'online.exe']+[DIR/(m+'.exe')for m in GROUPS]:assert digest(p)==lock['hashes'][p.relative_to(R.parent).as_posix()]
    return check_stage()['hp']
def tallies(lane,total,report=False):
    hp=config();RAW.mkdir(exist_ok=True)
    roots={(u['method'],int(u['a']),u['hp']):u for key in ['STAGED','REPLAN']for u in rows(DOC/f'{key}-ROOT.csv')}
    play=cash_engine();out=[]
    for a in BATCH[lane::total]:
        for i in (0,4,8):
            for exe,arms in GROUPS.items():
                if now()>=HAND and not report:return
                file=RAW/f'{exe}-{a}-{i}.csv'
                if report:assert file.with_suffix('.run').exists()
                z=play(exe,'cash',8,a,24,13,0,','.join(arms),file,','.join(hp[i:i+4]))
                assert len(z.splitlines())==4*len(arms)
                for x in csv.reader(z.splitlines()):
                    r=parse_record(x)
                    q=roots[r['m'],a,r['hp']]
                    assert all(abs(float(q[k])-r[k])<1e-8 for k in ['J','turns','segments'])and r['n']==int(q['states'])
                    out.append(dict(a=a,**r))
            print(a,i,now(),flush=True)
    if report:
        assert len(out)==1260
        save(DOC/'TALLY-ROOT.csv',out)
        totals=[]
        for grid,keys in [('all',BATCH)]+[(a,[a])for a in BATCH]:
            for m in sum(GROUPS.values(),[]):
                v=[q for q in out if q['a']in keys and q['m']==m]
                assert len(v)==12*len(keys)
                totals.append(dict(grid=grid,m=m,**{f:mean(u[f]for u in v)for f in
                      ['J','settled','loss','death','low','close','overrun']}))
        save(DOC/'TALLY-MEANS.csv',totals);print(totals[:5])
def score(lane,total,report=False):
    hp=config();TARGET.mkdir(exist_ok=True)
    run=types.FunctionType(sea.fullhp.__code__,dict(vars(sea),Z=TARGET,execute=invoke(),hp=lambda:hp))
    ref=truth();out=[]
    for a in BATCH[lane::total]:
        for i in (0,4,8):
            if not report and now()>=HAND:return
            if report:assert (TARGET/f'online-{a}-{i}.run').exists()
            u=run(a,'online',','.join(MORE),i)
            assert all(float(r['tail'])==0 for r in u)
            out+=u
    if report:
        assert len(out)==756
        save(DOC/'MORE-ROOT.csv',out)
        out+=rows(DOC/'REPLAN-ROOT.csv');summary=[]
        for group,cells in [('all',BATCH)]+[(a,[a])for a in BATCH]:
            for m in SEQ:
                v=[float(r['J'])-ref[int(r['a'])]for r in out if int(r['a'])in cells and r['method']==m]
                assert len(v)==len(cells)*12
                summary.append(dict(group=group,m=m,R=mean(v)))
        save(DOC/'MORE-R.csv',summary)
        print(summary[:6])
def meter_more():
    hp=config();target=DIR/'speed';target.mkdir(exist_ok=True);play=invoke();tab=[]
    for j,a in enumerate(BATCH):
        if now()>=HAND:return
        u=j%len(SEQ);order=SEQ[u:]+SEQ[:u]
        f=target/f'b-{a}.csv'
        z=play('online','bench',8,a,24,13,4,','.join(order),f,','.join(hp))
        cache={};meta=read(f.with_suffix('.run'))
        assert len(z.splitlines())==288
        for k,r in enumerate(csv.reader(z.splitlines())):
            m=r[1];i=k//24;t=k%24//6
            assert hp[i]==r[2]+'.'+r[3]and int(r[4])==t and (order[::-1]if t%2 else order)[k%6]==m
            assert cache.setdefault((m,i,t//2),r[9:])==r[9:]
            if not k%72:
                prev=Z/f'bench/cold-{i//3}-{a}.csv'
                assert read(prev.with_suffix('.run'))['sha']==digest(prev)
                old={(x[1],x[2],x[3],x[4]):x[9:]for x in csv.reader(prev.read_text().splitlines())}
            if m not in MORE:assert old[tuple(r[1:5])]==r[9:]
            tab.append(dict(a=a,m=m,rev=t%2,ms=int(r[7])/1e6,cpu=int(r[8])/1e6,peak=meta['peak']))
        print(a,len(tab),now(),flush=True)
    out=[]
    for group,grid in [('all',BATCH)]+[(a,[a])for a in BATCH]:
        for m in SEQ:
            v=[r for r in tab if r['m']==m and r['a']in grid]
            x=dict(group=group,m=m,n=len(v),ms=mean(r['ms']for r in v),cpu=mean(r['cpu']for r in v),
                   p95=np.quantile([r['ms']for r in v],.95),peak=max(r['peak']for r in v))
            if m==V:ref=x
            x.update(rel=x['ms']/ref['ms'],rel_cpu=x['cpu']/ref['cpu'])
            out.append(x)
    save(DOC/'MORE-TIME.csv',out);print(out[:6])
if __name__=='__main__':
    c=sys.argv[1]
    if c=='lock':register()
    if c=='risk':tallies(*map(int,sys.argv[2:]))
    if c=='extra':score(*map(int,sys.argv[2:]))
    if c=='time':meter_more()
