"""Fresh paired costs. Include entire cold runs and teardown. Validate old trace summaries."""
from online import *
import meter
ADDITIONAL=W/'repeatmeter'
COLD=Z/'bench'
POLICIES='plan0@7,F21@12,A1@7,A2@7,clock@7,plan0@6'
def lock():
    safe()
    additional=[OLD/'LOCK-TECH.json',DOC/'LOCK-FOLLOW.json',P/'meter.rs',P/'meter.py',Z/'online.exe',A/'meter.exe']
    assert read(OLD/'CLOSED.json')[A.name]['inventory']==digest(A/'evidence.sha256')
    old={p:h for h,p in (v.split(None,1)for v in (A/'evidence.sha256').read_text('utf8').splitlines())}
    assert old['meter.exe']==digest(A/'meter.exe')
    assert len(list(A.glob('timing1-time-*.run')))==25
    assert all(read(f)['binary']==old['meter.exe']for f in A.glob('timing1-time-*.run'))
    stamp('LOCK-REMETER',dict(secondary='follow-up time only. Same frozen i,a and roots, including unfavorable results.',
        grid=meter.grid,streams=24,policy=POLICIES,online=LABELS,bundle=BATCH,scope='8 distinct streams in forward/reverse pairs. All from cold creation through teardown.'),additional)
def single():
    assert read(DOC/'LOCK-REMETER.json')['plan']['policy']==POLICIES
    ADDITIONAL.mkdir(exist_ok=True)
    old=types.FunctionType(trial.execute.__code__,dict(vars(trial),ready=safe,W=A))
    def safe_exec(*args):
        if now()>=HAND:raise TimeoutError()
        return old(*args)
    def namepath(tag,typ,i,a):return ADDITIONAL/f'{tag}-{typ}-{i}-{a}.csv'
    f=types.FunctionType(meter.measure.__code__,dict(vars(meter),ready=safe,execute=safe_exec,namepath=namepath,W=ADDITIONAL))
    f('repeat',24,POLICIES)
    allrows=[];same=0
    for i,a in meter.grid:
        p=namepath('repeat','time',i,a)
        q=A/f'timing1-time-{i}-{a}.csv';r=read(q.with_suffix('.run'))
        assert r['sha']==digest(q)and r['binary']==digest(A/'meter.exe')
        prev={tuple(v[j]for j in (1,2,3,5,6)):v[14:]for v in csv.reader(q.read_text().splitlines())}
        matched={}
        for v in csv.reader(p.read_text().splitlines()):
            key=tuple(v[j]for j in (1,2,3,5,6));hp,seed,rev,m,h=key
            t=int(seed)-73000;arm=m+'@'+h
            if t<12 and arm!='plan0@6':
                assert prev[key]==v[14:]
                same+=1
            assert matched.setdefault((hp,seed,arm),v[14:])==v[14:]
            allrows.append(dict(i=i,a=a,m=arm,hp=hp,t=t,rev=int(rev),wall=int(v[12]),cpu=int(v[13]),
                actor=int(v[10]),life=int(v[11]),loss=int(v[17]),peak=read(p.with_suffix('.run'))['peak']))
    assert len(meter.grid)==25 and same*12==len(allrows)*5
    report=[]
    for group,fn in [('all',lambda r:True),('original',lambda r:r['t']<12),('additional',lambda r:r['t']>=12),
            ('forward',lambda r:not r['rev']),('reverse',lambda r:r['rev'])]:
        for arm in POLICIES.split(','):
            items=[r for r in allrows if fn(r)and r['m']==arm]
            q=dict(group=group,m=arm,n=len(items),peak=max(v['peak']for v in items))
            for k in ('wall','cpu','actor','life'):q[k]=mean(r[k]for r in items)/1.e6
            if arm=='plan0@7':base=q
            q.update(speed=base['wall']/q['wall'],cpu_speed=base['cpu']/q['cpu'])
            report.append(q)
    save(DOC/'SINGLE-AGAIN.csv',report)
    print('matches',same,len(allrows),[(v['m'],v['wall'],v['speed'])for v in report[:6]])
def repeat(level,limit=None):
    config=verify()
    COLD.mkdir(exist_ok=True)
    play=invoke()
    assert 0<level<=4
    for n in range(level):
        for b,a in enumerate(BATCH[:limit]):
            if now()>=HAND:return
            while ram()<6e9:safe(False);time.sleep(30)
            hps=config['hp'][3*n:3*(n+1)]
            # Seed j/2 maps to each of the eight keys in both actor orders.
            tag=COLD/f'cold-{n}-{a}.csv'
            offset=(b+n)%4;order=LABELS[offset:]+LABELS[:offset]
            result=play('online','bench',8,a,24,13,16,','.join(order),tag,','.join(hps))
            assert len(result.splitlines())==192
            print(n,a,round(read(tag.with_suffix('.run'))['elapsed'],2),now(),flush=True)
def summarize():
    config=verify()
    table=[];checks=0
    for n in range(4):
        for b,a in enumerate(BATCH):
            tag=COLD/f'cold-{n}-{a}.csv';meta=read(tag.with_suffix('.run'))
            assert meta['binary']==digest(Z/'online.exe')and meta['sha']==digest(tag)and meta['rc']==0
            rows0=list(csv.reader(tag.read_text().splitlines()))
            assert len(rows0)==192
            cache={};off=(b+n)%4;order=LABELS[off:]+LABELS[:off]
            hp0={}
            for idx,(op0,m,x,y,t,*r)in enumerate(rows0):
                i=3*n+idx//64;hp=x+'.'+y
                assert hp==config['hp'][i]and op0=='PERF'and int(t)==(idx%64)//4
                assert m==(order[::-1]if int(t)%2 else order)[idx%4]
                v=dict(zip('first play ns cpu code paid turns segments memo work'.split(),map(int,r),strict=True))
                key=(hp,int(t)//2,m)
                assert cache.setdefault(key,r[4:])==r[4:]
                if m=='D21':
                    if hp not in hp0:
                        prev=W/f'bench/duo2-{a}-{i}.csv'
                        assert digest(prev)==read(prev.with_suffix('.run'))['sha']
                        hp0[hp]={z0[4]:z0[9:13]for z0 in csv.reader(prev.read_text().splitlines())if z0[1]=='D21'}
                    assert hp0[hp][t]==r[4:8]
                    checks+=1
                table.append(dict(a=a,hp=hp,m=m,idx=int(t),peak=meta['peak'],**v))
    assert checks==4032 and len(table)==16128
    agg=[];bycell=[]
    def fold(group,dataset):
        sub=[]
        for m in LABELS:
            v=[u for u in dataset if u['m']==m]
            item=dict(group=group,m=m,n=len(v),peak=max(u['peak']for u in v),
                **{k:mean(u[k]for u in v)/1e6 for k in ('ns','cpu','first','play')},
                paid=mean(u['paid']for u in v),p95=np.quantile([u['ns']for u in v],.95)/1e6)
            if m=='D21':ref=item
            item.update(cost=item['ns']/ref['ns'],cpu_cost=item['cpu']/ref['cpu'])
            sub.append(item)
        return sub
    for a in BATCH:bycell.extend(fold(a,[v for v in table if v['a']==a]))
    for g,sub in [('all',table),('dev',[v for v in table if v['a']in CELLS]),('extra',[v for v in table if v['a']in COHORT]),
        ('forward',[v for v in table if not v['idx']%2]),('reverse',[v for v in table if v['idx']%2])]:
        agg.extend(fold(g,sub))
    save(DOC/'REPLAN-BENCH.csv',agg);save(DOC/'REPLAN-BENCH-CELLS.csv',bycell)
    print('OK',checks,len(table),[(v['m'],v['ns'],v['cost'])for v in agg[:4]])
if __name__=='__main__':
    t=sys.argv[1]
    if t=='lock':lock()
    if t=='single':single()
    if t=='bench':repeat(*map(int,sys.argv[2:]))
    if t=='report':summarize()
