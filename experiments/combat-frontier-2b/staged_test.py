"""The same inventory depth on both sides of a candidate comparison."""
from rerank import *
M=['A21','P32','N32','D21']
PILOT=[15,20,3,6]
OTHER=[a for a in BATCH if a not in PILOT]
def check_stage():
    lock=read(DOC/'LOCK-STAGED.json')
    assert lock['plan']['modes']==M
    for p in (S/'stage.exe',S/'staged.rs',X/'staged_test.py'):
        assert lock['hashes'][p.relative_to(R.parent).as_posix()]==digest(p)
    assert code_staged().encode()==(S/'staged.rs').read_bytes()
    return verify()
def run_groups(lane=0,total=1,review=False):
    target=S/'flow';target.mkdir(exist_ok=True)
    hp=check_stage()['hp']
    run=types.FunctionType(sea.fullhp.__code__,dict(vars(sea),Z=target,execute=engine(),hp=lambda:hp))
    past={(int(v['a']),v['hp'],v['method']):v for v in rows(A/'seapunk/flow.csv')if v['engine']=='grid3'}
    exact={(int(v['a']),v['hp']):float(F(v['value']))for v in rows(OLD/'SEA-ROOTS.csv')}
    full=[];summary=[]
    for b,a in enumerate(BATCH):
        if b%total!=lane:continue
        for k in (0,4,8):
            if now()>=HAND and not review:return
            if review:assert (target/f'stage-{a}-{k}.run').exists()
            while ram()<7e9:safe(False);time.sleep(35)
            data=run(a,'stage',','.join(M),k)
            assert len(data)==4*len(M)
            for v in data:
                assert float(v['tail'])==0
                health=v['hp'];m=v['method']
                if m in ('A21','D21'):
                    original=past[a,health,m]
                    assert all(v[key]==original[key]for key in ('J','states','segments','turns','initial','bid','first','second','tie')),(v,original)
                v.update(R=float(v['J'])-exact[a,health],gain=float(past[a,health,'A21']['J'])-float(v['J']))
                assert v['R']>=-1e-8
                full.append(v)
        for m in M:
            group=[r for r in full if r['a']==a and r['method']==m]
            assert [v['hp']for v in group]==hp
            summary.append(dict(a=a,m=m,pilot=a in PILOT,**{f:mean(float(r[f])for r in group)for f in
                    ('J','R','gain','turns','initial','first','second','states','segments','scans','refines','decisions')}))
    if not review:return
    assert len(full)==1008
    save(DOC/'STAGED-ROOT.csv',full);save(DOC/'STAGED-CELLS.csv',summary)
    stats=[]
    for name,grid in [('other',OTHER),('pilot',PILOT),('all',BATCH)]:
        for m in M:
            u=[r for r in summary if r['m']==m and r['a']in grid]
            l=sorted((r['gain'],r['a'])for r in u)
            stats.append(dict(grid=name,m=m,n=len(l),R=mean(r['R']for r in u),gain=mean(r['gain']for r in u),
                drop=mean(t for t,_ in l[:-1]),better=sum(t>1e-8 for t,_ in l),worse=sum(t< -1e-8 for t,_ in l),
                worst=l[0][0],low=l[0][1],best=l[-1][0],high=l[-1][1],largest=max(r['R']for r in u)))
    save(DOC/'STAGED-SUMMARY.csv',stats)
    print([(r['m'],r['R'],r['gain'])for r in stats[-4:]])
def time_all():
    hp=check_stage()['hp'];play=engine();t=S/'bench';t.mkdir(exist_ok=True)
    data=[]
    for b,a in enumerate(BATCH):
        if now()>=HAND:return
        k=b%4;order=M[k:]+M[:k]
        raw=play('stage','bench',8,a,24,13,8,','.join(order),t/f'{a}.csv',','.join(hp))
        assert len(raw.splitlines())==384
        seen={}
        for j,r in enumerate(csv.reader(raw.splitlines())):
            i=j//32;u=j%32//4
            assert r[2]+'.'+r[3]==hp[i]and r[1]==(order[::-1]if u%2 else order)[j%4]and int(r[4])==u
            if j%32==0:
                path0=W/f'bench/grid3-{a}-{i}.csv'
                assert digest(path0)==read(path0.with_suffix('.run'))['sha']
                expected={(z[1],z[4]):z[9:13]for z in csv.reader(path0.read_text().splitlines())}
            if r[1]in ('D21','A21'):assert expected[r[1],r[4]]==r[9:13]
            assert seen.setdefault((i,u//2,r[1]),r[9:])==r[9:]
            data.append(dict(a=a,m=r[1],ns=int(r[7]),cpu=int(r[8]),idx=u))
        print(a,len(data),now(),flush=True)
    assert len(data)==8064
    out=[]
    for name,grid in [('other',OTHER),('pilot',PILOT),('all',BATCH)]+[(a,[a])for a in BATCH]:
        for m in M:
            u=[r for r in data if r['m']==m and r['a']in grid]
            d=dict(grid=name,m=m,n=len(u),ms=mean(v['ns']for v in u)/1e6,cpu=mean(v['cpu']for v in u)/1e6,
                p95=np.quantile([v['ns']for v in u],.95)/1e6)
            if m=='A21':baseline=d
            d.update(ratio=d['ms']/baseline['ms'],cpuratio=d['cpu']/baseline['cpu'])
            out.append(d)
    save(DOC/'STAGED-TIME.csv',out)
    print(out[8:12])
if __name__=='__main__':
    op=sys.argv[1]
    if op=='lock':
        assert len(OTHER)==17
        stamp('LOCK-STAGED',dict(modes=M,other=OTHER,pilot=PILOT,time=8,grid='grid3',rule='STAGED.md'),
            [S/'stage.exe',S/'staged.rs',DOC/'STAGED.md',DOC/'RERANK-PILOT.csv',A/'seapunk/flow.csv',OLD/'SEA-ROOTS.csv'])
    if op=='score':run_groups(*map(int,sys.argv[2:]))
    if op=='report':run_groups(review=True)
    if op=='time':time_all()
