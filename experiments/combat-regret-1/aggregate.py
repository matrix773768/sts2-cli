"""Population definition and paired summaries. The certification interval and sampling error are separate."""
from study import *
from measure import *
from functools import lru_cache
@lru_cache(None)
def indices(n):
    rand=random.Random(62025)
    return [bytes(int(rand.random()*n)for _ in range(n))for k in range(10000)]
def interval(v):
    n=len(v);avg=sum(v)/n
    a=sorted(sum(v[j] for j in r)/n for r in indices(n))if len(set(v))>1 else [v[0]]*10000
    peak=max(range(n),key=lambda k:abs(v[k]))
    return dict(mean=avg,low=a[249],high=a[9749],peak=peak,drop=(sum(v)-v[peak])/(n-1),plus=sum(x>0 for x in v),minus=sum(x<0 for x in v))
def panel_data(final):
    z=lock();pop=rows('panel');cache={};records=[];fees=[]
    for ix in range(512):
        v,qs=get_input(z,ix);r=pop[v['i']];t=1
        paid=v['v']['B'][0][0];left=paid
        for h,q in enumerate(qs):
            s=sha(raw([r['entry'],q['s']]))
            task=z['tasks'][s];first=task['ix']==ix and task['h']==h
            assert [ix,h]in z['usage'][s]and task['i']==v['i']
            if s not in cache:
                assert first
                cache[s]=get(('more' if final and ix<128 else 'main')+'/'+s+'.gz')
            sol=cache[s]
            head=dict(s=s,ix=ix,i=v['i'],k=v['k'],enc=r['enc'],h=h,turn=t,only=q['only'],choice=q['choice'],menu=q['n'],
                  init=q['init'],cost=q['c'],left=left,paid=paid,first=int(first),enlarged=int(q['n']>q['init']))
            records.append((head,q,sol))
            left-=q['c'];t+=q['turn']
        assert left==0
    assert sum(t[0]['first']for t in records)==len(z['tasks'])==2029 and len(records)==2506
    return records
def summary(name,r):
    counts='cert near closed finite mistake exact big disagree novel improve harm'.split()
    return dict(group=name,n=len(r),once=sum(a['first']for a in r),games=len(set(a['ix']for a in r)),worlds=len(set(a['i']for a in r)),
        **{k:sum(a[k]>0 for a in r)for k in counts},open=sum(a['U']==INF for a in r),menu_open=sum(a['MH']==INF for a in r),
        unknown=sum(a['cap']==INF for a in r),overlap=sum(a['overlap']>0 for a in r),
        gen=sum(a['gl']>0 for a in r),sel=sum(a['sl']>0 for a in r),small=sum(a['cap']<=Q for a in r),
        regret=sum(a['reg']for a in r)/Q,omission=sum(a['gl']for a in r)/Q,selection=sum(a['sl']for a in r)/Q,
        lower=sum(a['L']for a in r)/Q,finite_upper=sum(a['cap']for a in r if a['cap']<INF)/Q,
        selected_upper=sum(a['su']for a in r if a['su']<INF)/Q,sel_open=sum(a['su']==INF for a in r),
        exact_selection=sum(a['sl']==a['su']for a in r),exact_gen=sum(a['gl']==a['gu']for a in r),
        saved=sum(a['improve']for a in r)/Q,hurt=sum(a['harm']for a in r)/Q)
def points(records,level):
    for head,q,z in records:
        h=min(level,len(z['RS'])-1)
        a=point(q,z,h)
        yield dict(**head,**a,level=z['RS'][h][1])
def detail(t):
    names=['ix','i','k','enc','h','turn','menu','init','only','choice','cost','left','level','pick','static','first','width','disagree']
    return dict(**{k:t[k]for k in names},**{k:hp(t[k])for k in 'L U ML MH B H reg cap gl gu sl su improve harm'.split()},sig=t['s'][:16])
def decompose(t):
    assert t and t[0]['h']==0
    head=t[0]
    actual=head['left'];lower=sum(v['reg']for v in t)/Q
    coverage=0;upper=0;done=False
    # Stop BEFORE the first decision lacking a tight upper on regret. Only current public data
    # decide the stop. The rest is covered by E[remaining realized paid] - optimal lower.
    for v in t:
        if v['cap']>Q//10:
            upper+=v['left']-v['L']/Q;done=True;break
        coverage+=1;upper+=v['cap']/Q
    return dict(ix=head['ix'],i=head['i'],k=head['k'],enc=head['enc'],n=len(t),actual=actual,lower=lower,
        entry_L=head['L']/Q,entry_U=hp(head['U']),entry_upper=actual-head['L']/Q,stopped_upper=upper,covered=coverage,
        hit=sum(x['mistake']for x in t),omission=sum(x['gl']for x in t)/Q,selection=sum(x['sl']for x in t)/Q,
        resolved=sum(x['exact']for x in t),unpriced=sum(x['cap']==INF for x in t))
def summarize(final):
    records=panel_data(final);timeline=[];tiers=[];breakdown=[];boot=[]
    for h in range(6 if final else 4):
        a=list(points(records,h));root=[x for x in a if not x['h']]
        first=[x for x in a if x['ix']<128]
        t=[x for x in a if x['first']]
        for tag,u in [('all',a),('entry',root),('unique',t),('key0',first)]:
            r=summary(tag,u)
            r.update(level=MILLION[h][0],nodes=sum(x['calls']for x in u if x['first']),distinct=sum(x['states']for x in u if x['first']),
               rows=sum(x['rows']for x in u if x['first']),lower_verified=sum(x['lower_checks']for x in u if x['first']),
               upper_verified=sum(x['upper_checks']for x in u if x['first']),chance_checks=sum(x['draw_checks']for x in u if x['first']),
               elapsed_ms=sum(x['elapsed']for x in u if x['first']))
            tiers.append(r)
        print(MILLION[h],len(t),sum(x['cert']for x in a),sum(x['mistake']for x in a),sum(x['reg']for x in a)/Q,
            sum(x['L']for x in root)/Q/512,sum(x['closed']for x in root)//4)
    if not final:return
    table('TIERS.csv',tiers)
    filters=dict(all=lambda x:True,unique=lambda x:x['first'],entry=lambda x:x['h']==0,other=lambda x:x['h']!=0,
       single=lambda x:x['menu']==1,competitive=lambda x:x['menu']>1,disagree=lambda x:x['disagree'],same=lambda x:not x['disagree'],
       extra=lambda x:x['enlarged'],multi_enemy=lambda x:False)
    multiple={hd['s']for hd,q,v in records if sum(bool(q['s'][k]) for k in [3,4,5,60,236])>=2}
    filters['multi_enemy']=lambda x:x['s']in multiple
    for k in range(1,5):filters[f'turn{k}']=lambda x,k=k:min(4,x['turn'])==k
    for s,f in filters.items():breakdown.append(summary(s,[x for x in a if f(x)]))
    by=defaultdict(list)
    for row in a:by[row['ix']].append(row)
    bouts=[decompose(u)for u in by.values()]
    assert len(bouts)==512 and all(len(set(x['entry_L']for x in bouts[j::128]))==1 for j in range(128))
    for metric in ('actual','lower','entry_L','entry_upper','stopped_upper','omission','selection'):
        m=[sum(x[metric]for x in bouts[i::128])/4 for i in range(128)]
        boot.append(dict(metric=metric,**interval(m)))
        print(metric,boot[-1])
    table('STAGES.csv',breakdown);table('BOUTS.csv',bouts);table('INTERVALS.csv',boot)
    cases=[detail(t)for t in a if t['reg']>0]
    if cases:table('ERRORS.csv',cases)
    save('readout/points.gz',a)
    table(OUT/'DETAIL.csv',[detail(t)for t in a])
    table('PILOT.csv',pilot_table())
def pilot_table():
    output=[]
    for run in ('deeppilot','directed'):
        rows0=list(auditrun(run))
        for h in range(4):
            a=[dict(**hd,first=1,**point(q,z,h))for hd,q,z in rows0]
            out=summary(run,a);e=[x for x in a if not x['j']]
            out.update(cap=BASIC[h][0],entrance=sum(x['L']for x in e)/Q,closed_entry=sum(x['closed']for x in e),
                elapsed=sum(x['elapsed']for x in a)/1e3)
            output.append(out)
    return output
if __name__=='__main__':summarize(int(sys.argv[1]))
