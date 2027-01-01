"""Single-sided observations and paired joint moments on the same physical clock."""
from time121 import *
from select121 import mechanics
import numpy as np
UNITS={'damage':30.,'paid':20.,'pressure':30.}
def outcome(hit,b=None,status='observed',**kw):
    if hit is None:return dict(hit=None,value=None,status=status,**kw)
    assert not hit or b is not None and b>=0
    return dict(hit=bool(hit),value=b if hit else None,status=status,**kw)
def answer(q,t,line=None):
    if 'reason'in t:
        why=t['reason']
        return outcome(False if why=='T'else None,status=why,terminal=t.get('terminal'))
    op=q['op'];tab=t.get('supply')
    if op=='maxDamage':
        assert q['window']==1
        if tab['trunc']:return outcome(None,status='truncated')
        items=[r for r in tab['live']if r[1]>=q['block']and r[2]>=q['reserve']]
        best=max(items,key=lambda r:r[0],default=None)
        return outcome(bool(best),max(0,best[0])if best else None,witness=best)
    if op=='minPaid':
        assert q['window']==2
        kind,w=minimum(tab,0)
        actual=any(any(e[0]=='launch121'and 'Attack'in e[4]for e in x['events'])for x in tab['leaves'])
        val=outcome(kind=='proved'if kind in ('proved','infeasible')else None,w['paid']if w else None,
            status=kind,attack=actual,witness=w)
        return val
    if op=='afterDown':
        r=target(line,q['window'],q['target'],q['other'])
        if r['status']=='observed':return outcome(r['success'],r['amount'],trace=r)
    elif op in ('paymentIfActive','paymentIfExpired'):
        r=power(line,q['window'],q['subject'])
        if r['status']=='observed':
            success=r['stock']>0 if op=='paymentIfActive'else r['start']>0 and not r['stock']and r['reason']=='expired'
            return outcome(success,r['cost'][0],trace=r)
    else:raise ValueError(op)
    return outcome(False if r['status']=='T'else None,status=r['status'],trace=r)
def vector(z):
    if z['hit']is None:return None
    if z['hit']:return [1,z['value'],z['value']**2]
    return [0,0,0]
def joint_moments(rows):
    weights=np.array([r['weight']for r in rows])
    assert abs(weights.sum()-1)<1e-10
    ans=[];missing=[];bounds=[]
    for side in (0,1):
        obs=[vector(r['sides'][side]['answer'])for r in rows]
        known=sum((p*np.array(o)for p,o in zip(weights,obs)if o is not None),start=np.zeros(3))
        unknown=sum(p for p,y in zip(weights,obs)if y is None)
        missing.append(unknown);bounds.append([known[0],known[0]+unknown])
        ans.append(known if not unknown else None)
    if any(missing):return dict(missing=missing,interval=bounds,means=ans,delta=None)
    cs=np.stack([np.subtract(*[vector(t['answer'])for t in r['sides']])for r in rows])
    return dict(missing=missing,interval=bounds,means=ans,delta=ans[0]-ans[1],se=cs.std(0,ddof=1)/math.sqrt(len(cs)))
def extract(pr,r,key,i,ticket):
    q=r['query'];word=r['actions'][i];at=r['step'];k=r['id']
    if not r['plan']:
        t=side(pr,r,word,key,q['limit'],r['target_index'])
        assert 'm'in t,(r['root'],t.get('reason'))
        a=answer(q,t)
        if q['task']=='R2'and a['hit']:replay(pr,r,key,t,a['witness'])
        return dict(m=t['m'],answer=a,data=t)
    seq=ticket['tape'];end=at+len(word)-1
    x=pr(k,seq,trace=True,fork=[at,key])
    assert x['end']==ticket['hp']and seq[:end+1]==r['prefix']+word
    assert x['trail'][end]['m'][word[-1]]=='EndTurn'
    assert sig(x['trail'][at]['b'])==r['root']
    assert not any(s['cuts']for s in x['trail'][at:end])
    line=datebook(x,end)
    m=line['origin']['b']
    if q['op']=='afterDown':
        for j in (q['target'],q['other']):assert x['trail'][at]['ids'][j]==line['origin']['ids'][j]
    check=[[sig(b),z]for b,z in books(dict(x,trail=x['trail'][end:]))]
    return dict(m=m,answer=answer(q,{},line),proof=sig(x),ledger=check,start=end)
def collect(label,limit='0',part='0',stride='1'):
    guard()
    roster=read(W/f'rosters/{label}.gz')
    start=time.monotonic();stats=Counter()
    with closing(Probe('pr4'))as pr:
        for j,r in enumerate(roster[:int(limit) or None]):
            if j%int(stride)!=int(part):continue
            p=W/f"v4/labels/{label}/{r['root']}.gz"
            if p.exists():continue
            tickets={}
            if r['plan']:
                file=W/f"tickets/{label}/{r['root']}.gz"
                if not file.exists():continue
                hist=read(file);assert hist['r']==r
                tickets={(t['key'],t['side']):t for t in hist['rows']}
                assert len(tickets)==len(hist['rows'])==len(r['seeds'])*2
            rows=[]
            for u in r['seeds']:
                arms=[extract(pr,r,u,i,tickets.get((u,i)))for i in (0,1)]
                if rows:assert all(a['m']==b['m']for a,b in zip(arms,rows[0]['sides'])),(r['root'],u,'pre-reveal mismatch')
                rows.append(dict(key=u,weight=1/len(r['seeds']),sides=arms))
            assert len(set(r['seeds']))==len(rows)
            z=joint_moments(rows)
            stats[r['task']]+=1;stats['resolved']+=int(z['delta']is not None)
            save(p,dict(r=r,rows=rows,est=z))
            if j%16==0:guard(False);print(label,j,stats,round(time.monotonic()-start,2),flush=True)
    print(label,stats,time.monotonic()-start,flush=True)
def margin(v):
    e=v['est'];unit=UNITS[v['r']['query']['unit']]
    if e['delta']is None:return None
    a=np.array(e['delta']);eps=np.maximum(np.array(e['se'])*1.5,[.01,unit*.01,unit**2*.01])
    return np.where(abs(a)>eps,np.sign(a),0)
def eligible(v):
    if v['est']['delta']is None:return False
    return v['r']['task']!='R2'or all(any(a['answer'].get('attack')for a in u['sides'])for u in v['rows'])
def summary(label):
    items=[read(p)for p in sorted((W/f'v4/labels/{label}').glob('*'))]
    stats=Counter();nz=Counter();src=Counter();dn=set();valid=0
    for v in items:
        r=v['r']
        if not eligible(v):continue
        valid+=1;stats[r['task']]+=1;src[r['source'],r['task']]+=1;dn.add(r['donor'])
        if any(margin(v)):nz[r['task']]+=1
    print(label,len(items),valid,len(dn),stats,nz,src,flush=True)
if __name__=='__main__':collect(*sys.argv[1:]);summary(sys.argv[1])
