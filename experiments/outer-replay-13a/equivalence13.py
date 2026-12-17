"""Measure same-query order effects and root sensitivity, including one maximum-loss-gap example."""
from statistics13a import *
def payload(ref):
    p=ASSET/ref['path']
    assert sha(p)==ref['sha256']
    return read(p)
def trace(items,y):
    i=next(i for i,t in enumerate(items) if t['seed']==1841400003)
    row=items[i]
    assert row['endpoints'][43]==row['endpoints'][56]
    tasks=read(job(12)/'design/TB-questions.json.gz')['tasks']
    refs=read(job(12)/'batches/TB.json.gz')['refs']
    out=[];sources=[]
    for t,ref in zip(tasks,refs,strict=True):
        if t['seed']!=row['seed'] or t['enemy']!='ENTOMANCER_ELITE':continue
        for j,m in enumerate(t['moves']):
            path=index(m)
            if path not in (43,56):continue
            receipt=payload(ref)
            b=payload(receipt['payload'])
            proof=b['records'][j*8+2]['proof'];v=receipt['rows'][j*8+2]
            e=proof['entry'];source=e['source'];sources.append(source)
            assert v['net']==y[i,0,1,path,2] and proof['verified'] and not proof['invalid']
            out.append(dict(seed=t['seed'],enemy=t['enemy'],fold='B',key_index=2,key=v['key'],actor=v['actor'],
                path=path,moves=m,tail=[c['kind'] for c in source['deck'][-2:]],
                hand=[c['kind'] for c in e['initial']['board']['hand']],loss=v['net'],proof=v['proof']))
    assert len(out)==2 and out[0]['key']==out[1]['key'] and out[0]['actor']==out[1]['actor']
    assert {k for k,v in sources[0].items() if v!=sources[1][k]}<={'deck','instances'}
    assert Counter(map(sig,sources[0]['deck']))==Counter(map(sig,sources[1]['deck']))
    assert abs(out[0]['loss']-out[1]['loss'])==50
    return out
def main():
    items=read(OUT/'inputs12.json.gz')
    obs=load(OUT/'observed12.npz')['loss']
    a,b=np.triu_indices(64,1);d=[]
    for i,t in enumerate(items):
        fp=np.array(t['endpoints'])
        for j,k in zip(a[fp[a]==fp[b]],b[fp[a]==fp[b]]):
            d.extend((obs[i,:,:,j]-obs[i,:,:,k]).ravel().tolist())
    z=np.abs(d)
    assert len(z)==40*32 and z.max()==50
    summary=dict(keys=len(z),different=int((z!=0).sum()),mae=z.mean(),max=int(z.max()),example=trace(items,obs))
    emit('same_query.json',summary)
    records=[]
    data=rows(OUT/'cases.csv')
    for model in ARMS[1:5]:
        main=[r for r in data if r['model']==model]
        v=[r for r in data if r['model']=='V7']
        assert [r['seed'] for r in main]==[r['seed'] for r in v]
        for metric,sign in [('X_gain',1),('G_gain',1),('M_gain',1),('all_rank',1),('local',-1),('common',-1)]:
            x=sign*np.array([float(a[metric])-float(b[metric]) for a,b in zip(main,v)])
            for i,t in enumerate(main):
                residual=np.delete(x,i)
                records.append(dict(model=model,metric=metric,seed=t['seed'],act=t['act'],value=x[i],average=x.mean(),
                   without=residual.mean(),influence=x.mean()-residual.mean(),positive=(x>0).sum(),negative=(x<0).sum()))
    table('root_influence.csv',records)
    print(summary)
if __name__=='__main__':main()
