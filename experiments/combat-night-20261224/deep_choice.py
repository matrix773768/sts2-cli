"""Choose before opening the FULL evaluation. Equal-bill is an offline matched ceiling.
Fixed and calibration policies do not require W times or evaluation samples at deployment."""
from nbase import *
from ncp import csvtext
from statistics import fmean
import math
CH=T/'chance'
YARD=T/'deeper'
def permitted(s,a):
    if a=='P':return not s['protected']
    return s['paths']['W']['witness']['kind']=='C' and s['w_access'] and not s['w_protected']
def rounds(i,m,s,a,n):
    if n==0 or not permitted(s,a):return []
    j=m['points'][a];d=m['points']['draw']
    by={(v['h'],v['j']):v for v in m['rows']}
    return [[by[h,j],by[h,d]]for h in range(n)]
def expense(rows):
    return sum(q['paid']for pair in rows for q in pair)
def audit_price(rows):
    return dict(cells=2*len(rows),side_cpu=expense(rows),side_wall=sum(q['wall']for pair in rows for q in pair),
        moves=sum(q['charge'].get('moves',0)for pair in rows for q in pair),rewinds=2*len(rows),
        actions=sum(q['charge'].get('physical',0)for pair in rows for q in pair),
        num_c=sum(len(q.get('leaves',[]))for pair in rows for q in pair),
        bcd=sum(sum(q['charge'].get(k,0)for k in 'BCD')for pair in rows for q in pair))
def load(tag):
    dec=read(YARD/(tag+'-roster.json'))
    f=YARD/tag
    m=read(f/'done.gz');a=read(f/'replay/readback.gz')
    assert a['done']==fh(f/'done.gz') and dec['roster']==fh(CH/'frozen'/f'plans_{tag}.gz')
    records=read(CH/'frozen'/f'plans_{tag}.gz');full=[]
    for i,(note,ref)in enumerate(zip(records,m['files'],strict=True)):
        p=f/ref[1];assert ref[2]==fh(p)and i==ref[0]
        x=read(p);assert x['tag']==i and x['ref']==sig(note)
        full.append(x)
    return dec,records,full
def bill(spec,rec,mats,ix,a):
    k=spec['k'];parent='P'if a=='P'else spec['reference']
    plan=lambda u:sum(mats[i]['base'][u]['paid'] for i in ix)
    subtotal=plan(parent);goal=plan('W')
    remaining=max(0,goal-subtotal);used=0;limit={i:0 for i in ix};full=0
    levels=[(i,rounds(i,mats[i],rec[i],a,k)) for i in ix if permitted(rec[i],a)]
    for h in range(k):
        for i,rs in levels:
            cost=expense([rs[h]])
            full+=cost
            # Strict fixed prefix. A single overrun closes the allocation; no cherry-picking cheap futures.
            if full<=remaining:limit[i]+=1;used=full
    avg=full/(k*len(levels))if levels else None
    return limit,dict(roots=len(ix),eligible=len(levels),full=full,total=goal,start=subtotal,used=used,
        next_cost=avg,units=round(remaining*k/full,6)if full else 0,paid=sum(limit.values()))
def lock(tag,donor='-'):
    assert not (CH/tag).exists()
    spec,rec,ms=load(tag);k=spec['k'];d=YARD/tag
    counters=[];inventory=[];limits={}
    if donor!='-':
        tariff=read(YARD/donor/'locked.json')
        assert tariff['role']=='calibration'
        limits=tariff['price']
        assert fh(YARD/donor/'replay/readback.gz')==tariff['keyproof']
    seen=set()
    for group in sorted({x['role']for x in rec}):
        ix=[i for i,x in enumerate(rec)if x['role']==group]
        for a in ('P','W'):
            coverage,prices=bill(spec,rec,ms,ix,a)
            inventory.append(dict(frame=group,base=a,**prices))
            for i in ix:
                m=ms[i];s=rec[i];stamp=m['identity'];bm=m['base']
                origin='P'if a=='P'else spec['reference']
                trials={'base':0,'bill':coverage[i]}
                for h in (1,2,4,8,12,16,24,32,k):
                    if h<=k:trials['k'+str(h)]=h
                if limits:
                    # Control on a disjoint donor panel. No use of the actual price or outcome of this root.
                    gate=int(sig(['calibration/fraction/v1',stamp])[:12],16)/16**12
                    n=limits[a]
                    trials['calibrated']=min(k,int(n)+int(gate<n-int(n)))
                for schedule,t in trials.items():
                    rows=rounds(i,m,s,a,t)
                    good=all(v.get('score') for g in rows for v in g)
                    costs=audit_price(rows);x=bm[origin];p=x['paid']
                    first=second=None
                    ended=sum('hp'in w for g in rows for w in g)
                    if rows and good:
                        first,second=[fmean(w[1]['score'][z]-w[0]['score'][z]for w in rows)for z in [0,1]]
                    counter=dict(i=i,tag=tag,frame=group,did=s['i'],source=s['root'],arm=a,dose=schedule,paid_k=len(rows),
                       paired_cpu=p+costs['side_cpu'],width_cpu=bm['W']['paid'],base_cpu=p,**costs,ends=ended,eligible=int(permitted(s,a)),
                       incomplete=int(not good),one=first,two=second,choose1=int(first is not None and first>1),
                       choose2=int(second is not None and second>1),loose=int(second is not None and second>0))
                    counters.append(counter)
                    if a=='W'and schedule=='base':
                        counters.append(dict(counter,arm='width',base_cpu=bm['W']['paid'],paired_cpu=bm['W']['paid']))
    frozen={}
    for a in ('P','W'):
        ix=[i for i in range(len(ms))]
        _,c=bill(spec,rec,ms,ix,a)
        frozen[a]=c['units']
    rates=put(d/'decisions.gz',counters)
    prices=put(d/'price.csv',csvtext(inventory))
    data=put(d/'locked.json',dict(role=spec['role'],before=now(),frozen=rates,fees=prices,keyproof=fh(d/'replay/readback.gz'),
       book=fh(YARD/(tag+'-roster.json')),script=fh(Path(__file__)),price=frozen,calibration=donor,imported=limits,
       rule='strictly more than one point for D1 and D2, ties stay, zero as sensitivity. No commitment past a reveal. D1 read as a shadow at same D2 price. bill is an ex-post CPU envelope with fixed public order and no outcomes; not an online arm. Primary development proposal is calibrated D2 plus P, with calibrated fast Width secondary.'))
    print(data,inventory,frozen,limits)
if __name__=='__main__':lock(*sys.argv[1:])
