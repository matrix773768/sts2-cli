"""Deterministic light tables derived from signed per-observation and per-entry receipts."""
from resultsro import *
import augmentro
def net_risk():
    rows=[]
    for r in roots('dev'):
        key=r['key']
        a=get(original(r));b=get('risk/G/'+key+'.gz')
        for name,rec in [('same',a),('G',b)]:
            s=rec['s'];init=s['risk'][0][0]if s['risk']else s['j']
            assert (s['menu'],s['nodes'],s['fuel'])==(a['s']['menu'],a['s']['nodes'],a['s']['fuel'])
            verifyss.decision(s,Counter())
            grid=s['columns']
            rows.append(dict(key=key,donor=r['donor'],method=name,start=init,end=s['j'],ms=fmt(rec['wall']*1e-6),
                     core=fmt(rec['ns']*1e-6),batch=len(grid),first=len(grid[0][2:])//2 if grid else 0,
                     second=len(grid[24][2:])//2 if len(grid)>24 else 0,paths=sum(len(z[2:])//2 for z in grid),
                     final=grid[72][4] if len(grid)>72 else '',adopt=int(init!=s['j'])))
    return rows
def wider():
    out=[]
    for name in ('dev','hard'):
        ref=judge(name,4)
        for r in roots(name):
            key=r['key'];a=get('pair/'+name+'/'+key+'.gz')
            narrow=a['samples'][2]
            wide=get('wide/'+key+'.gz')['sample'];m,n=a['ids']
            assert wide['base']==narrow['base']and wide['slots']==narrow['slots']==a['ids']
            old=mean(rawdiff(ref[key][m],ref[key][n]))
            for tag,s in [('three',narrow),('eight',wide)]:
                t=[x for y in s['runs']for x in y];assert len(t)==48
                gap=mean(rawdiff(*[list(col)for col in zip(*s['runs'])]))
                out.append(dict(key=key,phase=name,donor=r['donor'],menu=tag,
                  paths=len(t),n=sum(v[8][0]for v in t),items=sum(v[8][1]for v in t),wins=sum(v[0]>0 for v in t),
                  utility=sum(util(v[0])for v in t),miss=sum(x[8][0]-x[8][3]for x in t),
                  both=sum(x[0]==y[0]==0 for x,y in s['runs']),diff=fmt(gap),b7=fmt(old),gain=fmt(old*int(gap>0)),
                  ms=fmt(sum(v[7]for v in t)/1e6)))
    return out
def cases():
    rows=[]
    for r in roots('hard'):
        key=r['key']
        for tag,folder in [('three','cases'),('eight','widecases')]:
            x=get(folder+'/'+key+'.gz')
            for w in x['witness']:
                q=w['event']
                def act(what):
                    if not q:return ''
                    index=q[what]if what=='mu'else q[what][0]
                    return ' '.join(map(str,q['ops'][index][:2]))
                rows.append(dict(key=key,k=x['col'],slot=w['slot'],menu=tag,hpB=w['strong'],hpG=w['g'],hpMu=w['mu'],
                    turn=q['turn']if q else '',hp=q['hp']if q else '',energy=q['energy']if q else '',
                    match='full'if not q else 'ranking'if q['included']else 'suffix'if q['first']else 'first',
                    mu=act('mu'),selected=act('G'),b7=act('b7'),path=str(q['G'])if q else '',
                    alternative=str(q['b7'])if q else '',prices=','.join(str(round(v,3))for v in q['q'])if q else ''))
    return rows
def profile(labels):
    rows=sum([timing(label)for label in labels],[])
    clocks=[]
    for (lab,m),x in groups(rows,['label','method']):
        total=lambda k:sum(v[k]for v in x)
        clocks.append(dict(label=lab,method=m,n=len(x),ms=fmt(total('ms')/len(x)),p95=percentile([v['ms']for v in x]),
            max_ms=max(v['ms']for v in x),core=fmt(total('core')/len(x)),simulated=total('fights'),
            local=total('local'),child=total('child'),local_ms=fmt(total('localms')/len(x)),attempts=total('attempts'),
            legal=total('legal'),changed=total('changes'),second=sum(v['at']==2 for v in x),
            switches=sum(v['initial']!=v['j']for v in x),rank_diff=sum(v['j']!=v['other']for v in x),unsettled=total('gaps')))
    return rows,clocks
def patches(label):
    v=[]
    for f in sorted((OUT/'path'/label).glob('*.gz')):
        x=read(f)
        names=['oMid','cMid','ref']if label=='levels'else ['order','target','B0']
        a,b,c=[x['runs'][k]['s']for k in names]
        if a['detail'].get('short'):continue
        i=a['detail'];j=b['detail'];k=c['detail']
        assert i['early']==j['early']and i['ids']==j['ids']
        h=j['ids'];assert j['book']and len(j['book'])==len(i['book'])
        if i['at']==j['at']:assert i['book']==j['book']
        # A B0 ticket is comparable only on the same committed arm.
        # Even if B0 changes the finalists, one shared arm may be examined.
        for a0,s in zip(names[:2],[a,b]):
            d=s['detail']
            for t,slot in enumerate(h):
                delta=[];agreements=0;changed=0
                if slot in k['ids']:
                    m=k['ids'].index(slot)
                    for (l,p),(n,q)in zip(d['book'],k['book']):
                        assert l==n
                        dx=util(p[t][0])-util(q[m][0])
                        delta.append(dx);changed+=int(p[t][4]>0)
                        agreements+=int(dx==0)
                v.append(dict(label=label,key=x['r']['key'],method=a0,slot=slot,side=t,at=d['at'],deployed=int(s['j']==slot),
                    exposed=len(delta),first_changes=changed,equal=agreements,gain=fmt(mean(delta))if delta else '',
                    help=sum(y>0 for y in delta),hurt=sum(y<0 for y in delta),
                    switch=int(a['j']!=b['j']),shortlisted=int(slot in k['ids'])))
    return v
def enroll():
    out=[]
    for g in ['M','hard','dev','retest']:
        for row in entries(g):
            out.append(dict(row,roots=','.join(str(x['idx'])for x in roots(g)if x['id']==row['id'])))
    return out
def export_dev():
    q=pairs_table('dev','dev',4)+pairs_table('match','dev',4)+pairs_table('hard','hard',4)
    export('PAIR.csv',q);export('PAIR_SUMMARY.csv',pair_summary(q))
    export('RISK.csv',net_risk())
    w=wider();export('WIDTH.csv',w);export('WITNESS.csv',cases())
    for (label,menu),v in groups(w,['phase','menu']):
        print(label,menu,sum(x['wins']for x in v),sum(x['n']for x in v),
              fmt(mean(x['gain']for x in v)),fmt(mean(x['ms']for x in v)/48))
    a=augmentro.analysis(12);export('DISPUTES.csv',a)
    for (label,m),v in groups(a,['label','method']):
        print(label,m,sum(x['diff']for x in v),interval(v,'delta'))
    extra=rootscores('extra',12)
    export('RISK_DIFF.csv',extra);print('RISK',interval(extra,'du'))
    q=native('solo','dev');export('SOLO.csv',q);export('SOLO_SUMMARY.csv',costs(q))
    export('SOLO_DIFF.csv',native_sum(live_scores(q)))
def export_test():
    rows=rootscores('retest',16);export('ROOT_DIFF.csv',rows)
    export('FIRST.csv',summarize(rows))
    export('ENTRIES.csv',enroll())
    rows,clocks=profile(['small','levels','devfit','widepilot','retest'])
    export('DECISIONS.csv',rows);export('TIMING.csv',clocks)
    export('PATCH.csv',patches('levels')+patches('devfit')+patches('retest'))
    q=native('live','retest');export('COMBAT.csv',q);export('COST.csv',costs(q))
    v=live_scores(q);export('COMBAT_DIFF.csv',v);export('ONLINE.csv',native_sum(v))
if __name__=='__main__':
    if sys.argv[1]=='dev':export_dev()
    else:export_test()
