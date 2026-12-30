"""Trace two contrary hypotheses using locked receipts only. No scoring or new predictions."""
from envcx import *
def trace():
    examples=[]
    for key,j,i in [('w0091Boss-0',1,9),('w0091Boss-0',1,12),('w0592Boss-0',1,26)]:
        a=source('h',key)['data']['arms'][j]['rows'][i][-1]
        v=get('bindings/'+key+'.gz')['arms'][j]
        public,menu=v['bindings'][i]
        assert public==a['pub']
        for k,(m,b,d,e)in enumerate(zip(menu,a['menu'],a['bills'],v['solo'][i],strict=True)):
            assert m[0]==b[0]==e[0] and abs(m[1]-b[2])<1.e-6
            examples.append(dict(key=key,side=j,row=i,slot=k,hand=orjson.dumps(public['h']).decode(),
              binding=orjson.dumps(m[2]).decode(),base=b[2],deep=d,delta=d-b[2],solo=e[5],first=a['first'],best=a['chosen']))
    export('MECHANISM.csv',examples)
    key='w0091Boss-0'
    votes=get('receipts/locked/commit.json')
    file=OUT/f'receipts/locked/{key}.gz'
    assert digest(file)==votes['rows'][key]
    root=source('h',key)['data']['arms'][1]['rows']
    y=root[9][-1]
    out=[]
    for spec,p in zip(get('orders/h.gz')[key],read(file)['pred'],strict=True):
        j,rot,mode,k,S,T=spec
        if j!=1 or rot!=0 or mode!=0:continue
        assert 9 in T and not {0,12}&set(T)
        field=T.index(9)
        plan={n:p[n][1][field]for n in ['V1','V2','V3','V4','V4D']}
        out.append(dict(key=key,k=k,n=len(S),other=int(12 in S),sources='.'.join(map(str,S)),target=9,
                         **plan,cost=y['bills'][plan['V4']]-y['deep']))
    assert len(out)==8
    export('POMMEL.csv',out)
if __name__=='__main__':trace()
