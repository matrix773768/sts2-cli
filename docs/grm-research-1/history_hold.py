"""Historical development. Fill unrepresented fields using adjacent supported analogies."""
from history_transfer import *
def flexible(t,q,default):
    if q in t:return t[q],0
    code,n=fill_corner(t,q,default)
    if n:return code,1
    choices=[]
    for j in range(len(q)):
        for value in sorted(set(r[j]for r in t)):
            if value==q[j]:continue
            u=q[:j]+(value,)+q[j+1:]
            sub={r:v for r,v in t.items()if r!=u}
            v,m=fill_corner(sub,u,())
            if m and (u not in t or v==t[u]):choices.append((-m,j,u,v))
    return (min(choices)[-1],2)if choices else(default,3)
def go():
    pins();p=engine()
    a=unpack(H/'cross-5-corner.gz')
    table5={tuple(k):tuple(v)for k,v in a['labels']}
    test=course('dev',2)[5000:5512]
    probe=[]
    for q0,w,_ in test:
        for g,r in [(g,r)for g in (6,7,8,18)for r in (1,2)]+[(9,1)]:
            for flag in (0,1):
                q=[g,r,-1,*q0[3:]]
                q[6]=flag
                if g==9:
                    hits=[x[2]if x[1]==6 else x[1]for x in w]
                    base=[x[0]*h for x,h in zip(w,hits)]
                    y=max(x+q[3]*h for x,h in zip(base,hits))-max(base) if flag else max(hits)*q[3]
                else:y=v2(q,w)
                probe.append((q,w,y))
    assert len(probe)==512*18
    put(H/'order-check.gz',probe)
    def predict(t,k,kind):
        near=t[min(t,key=lambda r:(sum(a!=b for a,b in zip(r,k)),r))]
        if kind=='near':return near
        if kind=='corner':return fill_corner(t,k,near)[0]
        return flexible(t,k,near)[0]
    results=[];loo=[]
    for kind in ('near','corner','flex'):
        candidates={category(q)for q,w,y in probe}
        pred={k:predict(table5,k,kind)for k in candidates}
        out=evaluate(p,probe,pred)
        ok=out[:,-1].astype(bool).reshape(512,9,2)
        y=out[:,3].reshape(512,9,2)
        change=y[:,8,0]!=y[:,8,1]
        for name,hit in [('default',ok[:,:8:,:][:,:,0].reshape(512,4,2).all(-1)),('opposite',ok[:,:8,1].reshape(512,4,2).all(-1)),('all-four',ok[:,:8].reshape(512,4,4).all(-1)),('different',ok[change,8].all(-1)),('same',ok[~change,8].all(-1))]:
            results.append(dict(method=kind,kind=name,count=int(hit.sum()),n=hit.size))
        put(H/('order-check-'+kind+'.gz'),dict(mapping=sorted(pred.items()),output=out.tolist()))
        for key,c in table5.items():
            sub=dict(table5);del sub[key]
            z=predict(sub,key,kind)
            loo.append(dict(method=kind,key=str(key),word_seen=int(any(x[0]==key[0]for x in sub)),exact=int(z==c),proposal=' '.join(p.OPS[a]for a in z),teacher=' '.join(p.OPS[a]for a in c)))
        print(kind,[(a['kind'],a['count'],a['n'])for a in results[-5:]],'loo',sum(a['exact']for a in loo if a['method']==kind))
    table('order-sensitivity',results);table('old-key-removal',loo)
if __name__=='__main__':
    with job('history-order'):go()
