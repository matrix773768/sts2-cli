"""Offline, stable decision coordinates, no host calls."""
from hub5 import *

def clean(x):
    if type(x)==list:return [clean(t)for t in x]
    if type(x)==dict:return {k:clean(v)for k,v in x.items()if k not in {
        'native_profile','proof','verified','price_sec','batch_seconds','generation_ns','proposer','f5','query_ns'}}
    return x
def group(a):
    x=a['result'];w=x['world'];r=x['result']
    z=defaultdict(dict)
    for k in ('b_receipts','c_receipts','additional'):
        for item in (w['por']if k=='additional'else r)[k]:
            assert k not in z[item['step']]
            z[item['step']][k]=item
    return z
def decisions(a):
    x=a['result'];w=x['world']
    extra=group(a)
    for j,(l,m)in enumerate(zip(w['search_log'],w['por']['roots'],strict=True)):
        step=l['step'];n=l['count'];assert m[0]==[step,0]
        idx=l.get('chosen',l.get('chance_override'))
        if idx is not None:
            assert m[3]
            route=l['options'][idx]['actions']
        else:
            assert not m[3]
            route=[l.get('first_override',l.get('por_decision',l['actor']))]
        expected=[w['tape'][step:step+len(route)],step+len(route)]
        end=w['search_log'][j+1]['step']if j+1<len(w['search_log'])else w['steps']
        assert expected==[route,end],(step,route,end,expected)
        if 'f5'in l:assert route==l['f5']['commit'],step
        assert n==len(l['options'])and l['stats']['steps']<=192
        yield dict(step=step,actor=[l['actor'],l['baseline_binding'],l['turn'],l['pending_root'],l['legal']],
            budget=[l['stats'],m[0],m[2][:-1],m[3:]],prefix=l['prefixes'],options=l['options'],
            scores=l.get('scores'),conditional=clean(extra.pop(step,{})),rerank=l.get('co'),commit=[route,end],
            rest=clean({k:v for k,v in l.items()if k not in {'options','prefixes','stats','scores','co'}}))
    assert not extra

def delta(a,b,where=''):
    if a==b:return
    if isinstance(a,dict)and isinstance(b,dict)and set(a)==set(b):
        k=next(k for k in a if a[k]!=b[k])
        return delta(a[k],b[k],where+'.'+k)
    if isinstance(a,list)and isinstance(b,list)and len(a)==len(b):
        i=next(i for i in range(len(a)) if a[i]!=b[i])
        return delta(a[i],b[i],where+f'[{i}]')
    return [where,str(a)[:96],str(b)[:96]]
def first(a,b):
    x,y=[d['result']['world']for d in(a,b)]
    head=lambda q:[q['case'],q['b'],q['result']['world']['audit_root_public']]
    if head(a)!=head(b):return [-1,'entry',delta(head(a),head(b))]
    for old,new in zip(decisions(a),decisions(b)):
        for k in old:
            if old[k]!=new[k]:return [old['step'],k,delta(old[k],new[k])]
    def tail(q):
        w=q['result']['world'];p=w['por']
        return [len(w['search_log']),w['steps'],w['tape'],w['settled'],w['status'],w['ov_end'],w['ov_fights'],
            w['terminal_inventory'],q['result']['lanes'],p['cHead'],[t[:-1]for t in p['paid']],clean(p['pack']),
            [p[k]for k in ('mode','variant','cap','counts','poraudit','twins','public')]]
    if tail(a)!=tail(b):return ['end','settlement/work',delta(tail(a),tail(b))]
def check(name,modes):
    for p in sorted((W/name/'r').glob('*.gz')):
        a=get(p)
        for m in modes:
            f=first(a,get(W/name/m/p.name))
            if f:print(p.stem,m,f,flush=True)
if __name__=='__main__':check(*sys.argv[1:])
