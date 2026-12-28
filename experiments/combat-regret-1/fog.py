"""Read out the omitted line without changing the order or budgets of any discovery probes."""
from study import *
def recover():
    lock();x,q=read('panel',13);q=q[1]
    r=rows('panel')[13];assert r['enc']=='FOGMOG_NORMAL'
    prior=get('cases/extra/13-1.gz')
    assert prior['RS'][-1][14]<1900000 and prior['RS'][-1][5]==21
    original=[list(v[19].to_bytes(v[20],'little'))for v in q['a']]
    choices=[]
    with ref()as p:
        reader=Reader(p,r)
        def follow(s,path,paid):
            for a in reader.menu(s):
                if not path and a!=21:continue
                fee,draw,turn,d,law=reader.edge(s,a)
                u=next(iter(law));seq=path+[a]
                if turn or draw or len(law)>1 or won(u)or u[55]:
                    choices.append([seq,paid+fee,len(law)])
                else:follow(u,seq,paid+fee)
        follow(tuple(q['s']),[],0)
    print('routes starting with 21',len(choices))
    paths=original+[z[0]for z in choices if z[0]not in original]
    aa=[[0]*19+[int.from_bytes(bytes(t),'little'),len(t)]for t in paths]
    assert len(aa)<=512
    with serve('b')as sv:
        v=solve(sv,r,dict(q,a=aa,n=len(aa)),GIANT,1,1200,1900000)
    n=len(aa);m=q['n']
    for i,w in enumerate(v['RS']):
        # RS[17:22] counts proof-checking operations, which must cover extra routes now.
        assert w[:17]==prior['RS'][i][:17]
        assert all(k>=q0 for k,q0 in zip(w[17:22],prior['RS'][i][17:22]))
        assert v['RC'][i*n:i*n+m]==prior['RC'][i*m:(i+1)*m]
    low=v['RS'][-1][3]
    selected=[paths[i]for i,t in enumerate(v['RC'][-n:])if t[6]==low]
    assert selected and all(seq not in original for seq in selected)
    out=dict(all21=choices,menu=paths,attained=selected,raw=v)
    print('attained',low/Q,selected[:6])
    save('cases/fog.gz',out)
if __name__=='__main__':recover()
