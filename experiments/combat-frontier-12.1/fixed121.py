"""Keep historical eligibility distinct from common post-decision support."""
from frozen121 import *
METHODS=['B','E','H','T0','T1','L','metadata']
def matched():
    out=[];pick=[];cost=Counter()
    for row in read(F/'common/fixed.gz'):
        root=row['root'];item=read(W/f'common/{root}.gz')
        proof=read(F/f'proof/fixed/{root}.gz')
        cols=defaultdict(dict)
        for p in proof['rows']:
            j=row['actions'][p['a']]
            assert p['key'] not in cols[j]
            cols[j][p['key']]=p['hp']
        z=row['picks']['Plan']
        ss=list(item['scores'].values())
        pick.append([root,[[x[k]for k in ('first','provisional','pick')]for x in ss]])
        for a in row['actions']:
            if a==z:continue
            assert set(cols[a])==set(cols[z])and len(cols[z])==16
            truth=[cols[a][u]-cols[z][u]for u in sorted(cols[z])]
            y=np.mean(truth)
            def diff(k):
                return [None if x[k][a]is None or x[k][z]is None else x[k][a]-x[k][z]for x in ss]
            legacy=[row['same'][m]['values']for m in read(F/'brief/gatebook.json')['fixed']]
            old_ok=all(x[z]is not None and x[a]is not None for x in legacy)
            out.append([root,row['donor'],a,z,y,diff('c'),diff('values'),truth,old_ok])
        cost.update(leaves=len(item['leaves']),roots=1,tested=len(item['inject']))
    groups={}
    for stage,col,req in [('C1',5,[5]),('newOnly',6,[6]),('verified',6,[6]),('matchedC1',5,[5,6]),('matchedAfter',6,[5,6])]:
        assert sum(r[-1]for r in out)==144
        rs=[v for v in out if all(None not in v[i]for i in req) and (stage in ('C1','newOnly')or v[-1])]
        agg=defaultdict(list)
        for root,d,*_ in rs:agg[root,d]=[]
        for v in rs:agg[v[0],v[1]].append(np.array(v[col])-v[4])
        rooterr=np.stack([abs(np.stack(e)).mean(0)for e in agg.values()])
        donor=[d for r,d in agg]
        pred=np.array([v[col]for v in rs]);y=np.array([v[4]for v in rs])[:,None]
        delta={METHODS[a]+'-'+METHODS[b]:ci(rooterr[:,a]-rooterr[:,b],donor)for a,b in ((2,0),(4,3),(1,0),(5,3),(6,0))}
        groups[stage]=dict(pairs=len(rs),raw=abs(pred-y).mean(0),mean=rooterr.mean(0),delta=delta,
            hit=(pred*y>0).sum(0),wrong=(pred*y<0).sum(0),zero=int((y==0).sum()))
        print(stage,len(rs),len(agg),groups[stage]['raw'].round(4),np.round(delta['H-B'],4))
    assert groups['C1']['pairs']==176 and groups['verified']['pairs']==sum(r[-1] and None not in r[6]for r in out)
    a=np.array([p[1]for p in pick])
    change=(a!=a[:,0:1]).sum(0)
    print(cost,change)
    save(W/'frozen/matched.gz',dict(groups=groups,raw=out,pick=pick,change=change,cost=cost))
if __name__=='__main__':matched()
