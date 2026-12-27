"""Freeze only on public strata. No episode result, seed, HP, hand or intent is read by the sampler."""
from roll8 import *
import pw8
from collections import defaultdict,Counter
def frame_key(t,a):
    return dict(key=t['id'],room=t['room'],rank=t['rank'],area=t['area'],donor=t['donor'],old=a['previous'],
                lanes=t['targets'],held=t['hold'],prior=t['prior'])
def pack(scan):
    reserved=read(Z/'donors.gz')['reserved'];known=set(read(Z/'donors.gz')['exposed'])
    assert not set(reserved)&known
    for r,t,a in zip(preflight(),read(Z/'census.gz'),read(Z/f'scan/{scan}.gz')['rows'],strict=True):
        assert key(r)==t['id']==a['key']and r['rank']==t['rank']==a['rank']
        assert (r['donor']in reserved)==t['hold'] and (r['donor']in known)==t['prior']
        assert a['previous']==(not t['bars']) and sha(r['donor'].encode())[:16]==t['donor']
        if a['menu']:yield frame_key(t,a)
def tie(x):return sha(raw(['S8-area-pair-1',x]))
def group(pool,normal,weak):
    cells=defaultdict(list)
    for t in pool:cells[t['room'],t['area']].append(t)
    areas=Counter();counts=Counter();old=Counter();joint=Counter()
    need=dict(Normal=normal,Weak=weak)
    picked=[]
    for j in range(normal+weak):
        room='Normal'if need['Normal'] and (not need['Weak']or (normal-need['Normal'])*(normal+weak)<=normal*j)else'Weak'
        keys=[a for a in sorted(cells)if a[0]==room and cells[a]]
        cell=min(keys,key=lambda a:(areas[a],tie([j,a])))
        def priority(t):
            k=counts[t['donor']]
            cohort=cell,t['old']
            return (k>=3,old[cohort]>old[cell,not t['old']]+1,0 if k else 1,
                    old[cohort],joint[room,t['lanes']],tie(t['donor']),tie(t['key']))
        v=min(cells[cell],key=priority);cells[cell].remove(v)
        areas[cell]+=1;counts[v['donor']]+=1;old[cell,v['old']]+=1;joint[room,v['lanes']]+=1
        picked.append(v);need[room]-=1
    return picked
def contract(tag,scan,arm):
    preflight()
    assert git('rev-parse','HEAD')==HEAD and git('branch','--show-current')=='research/m1-rep-9d2a'
    assert not git('diff','--cached','--name-only')
    assert not (Z/'freeze.json').exists()
    meta=read(Z/f'build/{tag}/meta.json')
    assert meta['source']==libs()and meta['driver']=={p.relative_to(H).as_posix():hashfile(p)for p in (H/'driver').rglob('*')if p.is_file()}
    assert meta['binary']==hashfile(Z/f'build/{tag}/service.exe')
    assert read(Z/f'scan/{scan}.gz')['tag']==tag
    assert pw8.check_sources()==read(Z/'verified-base.json')
    names=['donors.gz','parent.json','gates.gz','layers.gz','contracts.json','verified-base.json','census.gz','memory-all.gz','life8.gz',
           'observer/life.exe',f'build/{tag}/service.exe',f'build/{tag}/meta.json',f'build/{tag}/code.zip',f'scan/{scan}.gz']
    return dict(tag=tag,scan=scan,arm=arm,budget=BUDGET[arm],at=timestamp(),branch=git('branch','--show-current'),head=HEAD,
                input_sha={n:hashfile(Z/n)for n in names},code={p.name:hashfile(p)for p in H.glob('*.py')},
                audit=dict(primary='Normal P and W minus math. Common triplets. Arithmetic means per entry.',
                targets=[1,2,3],group='DEV paired exploratory. Area spread. No extrapolation to random runs.',
                sensitivity='Each separate baseline pair, equal weight all, equal room weight, both alive.',
                failure='Keep missing and reject incomplete, invalid bills or unverified rows. No replacement.',
                clock='Max per battle wall divided by P. Limit 20 inclusive. Also report job CPU.',
                repeat='Repeat full pairs once for P wall under 20 ms, wall ratio >= 15, zero wall, or a clock anomaly. Keep first.',
                bootstrap=[2512719,10000,'opening cluster, nearest rank 2.5 and 97.5 percent'],
                sampling='Each room, balance encounter then donor and scope. Break ties by fixed public hash.',
                alternate='Check a second native edge for all primary battles, and every 16th extra. Sample public recovery.',
                stop='Total deadline from control. Halt heavy jobs early to allow audit and delivery.',
                sequence='Transfer P W candidate, cold replay, then remaining coverage P candidate and cold replay.',
                rotations='Left rotate each successive entrance. Repeats reverse the first pair.',
                primary_rows=256,main_room_n=184,other_room_n=72,
                scope='Transfer max and all-pair max separately. Count a pass only with all mandatory repeats stable and within 20.',
                exposure='All rows DEV-only. Prior membership means recognised S4-S7 development exposure and upstream used flags. Earlier full-board static checks also covered reserved donors.',
                additional='Remainder is a coverage audit only, two arms without W. Development and transfer are reported separately.',
                loss='Gross HP debits before end healing. Finite-life native death truncation. Never impute a missing strategy as a draw.',
                denominator=8192))
def freeze(tag,scan,arm):
    c=contract(tag,scan,arm)
    pool=list(pack(scan))
    warm=next(t for t in pool if t['rank']==read(Z/'schedule/early.json')['rows'][0]['rank'])
    assert not warm['held']
    test=group([t for t in pool if t['held']],184,72)
    assert len(test)==len({t['key']for t in test})==256 and not any(t['prior']for t in test)
    # Finish every remaining admissible case once. No overlap with the
    # main 256. Prewarm is measured again in the supplement in its order.
    booked=set(t['key']for t in test)
    rest=sorted((t for t in pool if t['key']not in booked),key=lambda t:tie(t['key']))
    assert len(rest)+len(test)==len(set(t['key']for t in pool))
    for label,rows in [('transfer',test),('balance',rest)]:
        out='schedule/'+label+'.json'
        assert not (Z/out).exists()
        c['input_sha'][out]=save(out,dict(scan=scan,rows=[warm]+rows))
    c['transfer_donors']=len(set(t['donor']for t in test))
    c['extras']=len(rest)
    c['seal_at']=timestamp()
    assert not (Z/'frozen').exists()
    h=save('freeze.json',c)
    save(D/'LOCK.json',dict(tag=tag,arm=arm,budget=c['budget'],at=c['seal_at'],seal=h,solver=read(Z/f'build/{tag}/meta.json'),
                                audit=c['audit'],schedule={n:v for n,v in c['input_sha'].items()if n.startswith('schedule')},
                                donors=c['transfer_donors'],reserve=256,extras=len(rest)))
    print(h,c['seal_at'],len(test),len(rest),c['transfer_donors'])
def verify():
    c=read(Z/'freeze.json')
    assert read(D/'LOCK.json')['seal']==hashfile(Z/'freeze.json')
    for k,v in c['code'].items():assert hashfile(H/k)==v,k
    for k,v in c['input_sha'].items():assert hashfile(Z/k)==v,k
    assert list(BUDGET[c['arm']])==c['budget']
    return c
if __name__=='__main__':freeze(*sys.argv[1:])
