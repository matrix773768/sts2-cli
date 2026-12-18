"""Denominator checks for the interpretation of target hits, fortuitous hits and missing links."""
from cd import *
import math
def main():
    safe(True)
    doc=obj(L/'battles.json.gz');by={r['unit']:r for r in [dict(zip(doc['columns'],row)) for row in doc['rows']]}
    stats=read(L/'review.json')
    assert len(by)==stats['n'] and sum(1 for x in by.values() if x['union_hit'])==stats['hit']
    groups=read(Z/'tables.json')['panels'];detail=defaultdict(list)
    for f in read(Z/'evidence.json')['blocks']:
        for v in load(f)['rows']:
            if v['status']!='FULL':continue
            for t in FOCUS:
                m=v['metrics'][t]
                detail[v['unit']].append((t,m['pair'],m['strict'],m['broad_effect'],m['broad'],m['hit'],m['unknown'],m['ambiguity']))
    rows=[]
    for name,ids in groups.items():
        for tag in FOCUS:
            seq=[(pair,s,b,a,h,u,amb) for i in ids for t,pair,s,b,a,h,u,amb in detail[i] if t==tag]
            rows.append(dict(panel=name,tag=tag,full=len(seq),paired=sum(p for p,*_ in seq),
                 broad_effect_no_link=sum(b and not s for p,s,b,a,h,u,z in seq),
                 paired_effect_no_link=sum(p and b and not s for p,s,b,a,h,u,z in seq),
                 paired_broad_after_no_hit=sum(p and a and not h for p,s,b,a,h,u,z in seq),
                 unpaired_broad_after=sum(not p and a for p,s,b,a,h,u,z in seq),ambiguous=sum(z for *_,z in seq),
                 event_unknown=sum(u for p,s,b,a,h,u,z in seq),technical=len(ids)-len(seq)))
    table('attribution.csv',rows)
    out=[];refs=read(Z/'lock.json')['B']
    for source in ('open','natural'):
        for tag in ('block','exhaust','combined'):
            cells=[source+'-'+k for k in (FOCUS if tag=='combined' else [tag])]
            ids=set(i for k in cells for i in refs[k])
            data=[by[i] for i in sorted(ids)]
            assert len({x['h'] for x in data})==len(ids) and all(x['status']=='FULL' for x in data)
            direct=[r for r in data if any(source+'-'+k in r['B'] and source+'-'+k in cells for k in r['tags'])]
            any_hit=[r for r in data if r['union_hit']]
            cpu=sum(r['cpu']+r['proof_cpu'] for r in data)
            k=len(direct);n=len(data);z=1.95996398454
            mid=(k+0.5*z*z)/(n+z*z);rad=z*math.sqrt(k*(1-k/n)+0.25*z*z)/(n+z*z)
            out.append(dict(source=source,cell=tag,distinct=n,direct=k,any_hit=len(any_hit),
                    accidental=len(any_hit)-k,union_C=sum(r['union_Cs'] for r in data),verified_cpu=cpu,
                    direct_hr=3600*k/cpu,union_hr=3600*len(any_hit)/cpu,
                    wilson_low=max(0,mid-rad),wilson_high=min(1,mid+rad),reused_A=sum(r['A'] for r in data)))
    table('screened.csv',out)
    context=obj(Z/'context.json.gz');assert len(context['rows'])==stats['full']
    assert sum(x['C'] for x in context['rows'])==stats['checks']['cs']
    assert all(x['strict']==by[x['unit']]['union_hit'] and x['visible']==by[x['unit']]['union_visible'] for x in context['rows'])
    totals=Counter((x['arm']=='original',x['win']) for x in context['rows'])
    extra=dict(verified=True,context=pin(Z/'context.json.gz'),review=sha(L/'review.json'),
        full_by_condition=[[int(orig),win,n] for (orig,win),n in sorted(totals.items())],
        exposure=sha(L/'contexts.csv'),unused=sha(L/'unused.csv'),screened=sha(L/'screened.csv'),attribution=sha(L/'attribution.csv'))
    emit('extra.json',extra)
    print(extra,flush=True)
if __name__=='__main__':main()
