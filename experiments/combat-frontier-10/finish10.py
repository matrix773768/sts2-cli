"""Statistical reader for the two passes. No actor or simulator imports."""
from lab10 import *
import numpy as np
import orjson
def get(p):return orjson.loads(gzip.decompress(p.read_bytes())if p.suffix=='.gz'else p.read_bytes())
ARMS=tuple(verify('FINAL')['modes'])
def data():
    verify('FINAL');pan=get(H/'confirm.gz');order=[];times={};out=[];paths=[];versus=[]
    for index,tag in enumerate(('forward','backward')):
        diary=get(H/'matches'/tag/'order.json')
        assert diary['arms']==list(ARMS)and diary['reverse']==bool(index)
        assert len(diary['order'])==len(pan)*len(ARMS)
        for k,(n,i,m,offset,elapsed,r)in enumerate(diary['order']):
            assert k==n and r[0]==pan[i][0]['id'] and r[1]==m
            if index:assert order[-1-n]==(i,m)
            else:order.append((i,m))
            times[tag,r[0],m]=r
    for r,b in pan:
        name=r['id'];proof=get(W/'review'/(name+'.gz'))
        assert len(proof['rows'])==len(ARMS)
        holds={}
        for row in proof['rows']:
            m=row['mode'];charges=[];arm=None
            for tag in ('forward','backward'):
                z=get(W/tag/m/(name+'.gz'))
                assert z['case']==r and z['b']==b and not z.get('offline')
                if m in ('P','T'):
                    c=z['control'];fee=c['whole'];hp=c['settled'];arm=c.get('backend','P')
                    assert [c[k]for k in ('paid','drink','discard')]==[row[k]for k in ('paid','drinks','discard')]
                else:
                    c=z['result'];fee=c['outer7'];hp=c['world']['settled'][0]['hp'];arm='public'
                    assert abs(c['wall']*1e9-fee)<.5 and c['inner7']<=c['wall']
                    if not charges:holds[m]=c['world']
                p=times[tag,name,m]
                assert p[3]==hp==row['hp'] and abs(fee*1e-9-p[2])<.000051
                charges.append(fee/1e9)
            counts=row['counts']
            out.append(dict(id=name,cell=r['cell'],donor=r['donor'],method=m,engine=arm,hp=hp,win=int(hp>0),paid=row['paid'],
               potions=row['drinks'],discard=row['discard'],s1=charges[0],s2=charges[1],seconds=st.mean(charges),
               roots=counts.get('roots',0),offered=counts.get('evaluated',0),usable=counts.get('usable',0),
               swaps=counts.get('changed',counts.get('rerank',0)),share=row['shared']))
        for m in ['N0','N1','N2']:
            world=holds[m];plan=holds['Plan'];hot=Counter();changes=0;start=None
            for l in world['search_log']:
                f=l['f6'];a=f.get('result7',{});q=a.get('neural10')
                if not q:
                    hot['bypass_'+a.get('reason',f.get('outcome','single'))]+=1
                    continue
                hot['neural']+=1
                for k in ('network_ns','plan_ns','transfer_ns','features_ns','pack_ns','record_ns','miss','calls'):hot[k]+=q[k]
                import zlib,base64
                x=np.frombuffer(zlib.decompress(base64.b64decode(q['vector'])),dtype=np.float32).reshape(-1,783)
                if m!='N0':hot['full' if (x[:,654]==1).all()else 'partial' if (x[:,654]==1).any()else 'none']+=1
                if q['previous']==a['pick']:continue
                changes+=1
                if start==None:
                    start=l['step']
                    before=next(z for z in plan['search_log']if z['step']==start)['f6']
                    assert world['tape'][:start]==plan['tape'][:start]
                    assert before['offer']['words']==q['words'] and before['pick']==q['previous'] and before['result7']['values']==a['values']
                    old=a['values'][q['previous']];new=a['values'][a['pick']]
                    paths.append(dict(id=name,mode=m,step=start,turn=l['turn'],delta=world['settled'][0]['hp']-plan['settled'][0]['hp'],
                        baseline=q['previous'],after=a['pick'],immediate=int(q['words'][a['pick']][0]!=q['words'][q['previous']][0]),
                        gap=q['values'][a['pick']]-q['values'][q['previous']],prior=new-old if old!=None and new!=None else '',
                        tape=int(world['tape']!=plan['tape'])))
            if start==None:assert world['tape']==plan['tape']
            assert changes==next(v['counts'].get('changed',0)for v in proof['rows']if v['mode']==m)
            versus.append(dict(id=name,cell=r['cell'],method=m,roots=len(world['search_log']),changes=changes,
                **{field:hot[field]for field in ('neural','bypass_single','bypass_win','bypass_none','bypass_incomplete','bypass_alone',
                  'full','partial','none','network_ns','plan_ns','transfer_ns','features_ns','pack_ns','record_ns','miss','calls')}))
            assert len(world['search_log'])==hot['neural']+sum(v for k,v in hot.items()if k.startswith('bypass'))
    assert len(times)==len(out)*2
    table('COMPUTE',versus);table('FIGHTS',out);table('SWITCH',paths)
    return out
def rating(raw):
    donors=sorted({r['donor']for r in raw});n=len(donors);assert n==51
    ids=sorted({r['id']for r in raw})
    by={(r['id'],r['method']):r for r in raw}
    assert len(raw)==len(by)==len(ids)*len(ARMS)
    # Keep donor multiplicities across all cells in the same bootstrap row.
    columns=['hp','win','paid','potions','discard']
    matrix=np.zeros((n,4,len(ARMS),len(columns)));density=np.zeros((n,4))
    for i,name in enumerate(donors):
        for j,cell in enumerate(CELLS):
            keys=[k for k in ids if by[k,'P']['donor']==name and by[k,'P']['cell']==cell]
            if not keys:continue
            density[i,j]=1
            matrix[i,j]=np.array([[[by[k,m][m0]for m0 in columns]for m in ARMS]for k in keys]).mean(axis=0)
    num=matrix.sum(axis=0);den=density.sum(axis=0)
    cells=num/den[:,None,None];avg=cells.mean(axis=0)
    rng=np.random.default_rng(880224)
    sample=rng.integers(n,size=(10000,n));w=np.array([np.bincount(a,minlength=n)for a in sample])
    assert (w@density).min()>0
    def aggregate(weights):
        count=weights@density
        sums=(weights@matrix.reshape(n,-1)).reshape(-1,*matrix.shape[1:])
        return (sums/count[:,:,None,None]).mean(axis=1)
    draws=aggregate(w);out=aggregate(1-np.eye(n))
    assert np.allclose(aggregate(np.ones((1,n)))[0],avg)
    summary=[];compare=[];timing=[]
    for i,m in enumerate(ARMS):
        one=[by[k,m]for k in ids]
        for j,c in enumerate((*CELLS,'equal')):
            source=[r for r in one if c=='equal'or r['cell']==c]
            v=avg[i]if c=='equal'else cells[j,i]
            summary.append(dict(method=m,cell=c,entries=len(source),donors=len({x['donor']for x in source}),
                **dict(zip(columns,v)),rawWins=sum(r['win']for r in source),rawPotions=sum(r['potions']for r in source),
                rawPaid=sum(r['paid']for r in source),edits=sum(r['swaps']for r in source)))
        for j,b in enumerate(ARMS):
            if i==j:continue
            ds={k:by[k,m]['hp']-by[k,b]['hp']for k in ids}
            low,high=np.quantile(draws[:,i,:2]-draws[:,j,:2],[.025,.975],axis=0)
            without=out[:,i,0]-out[:,j,0];q=without.argmin()
            compare.append(dict(arm=m,ref=b,delta=avg[i,0]-avg[j,0],lower=low[0],upper=high[0],winDelta=avg[i,1]-avg[j,1],
                winLow=low[1],winHigh=high[1],rescued=sum(by[k,m]['win']>by[k,b]['win']for k in ids),
                lost=sum(by[k,m]['win']<by[k,b]['win']for k in ids),worst=min(ds.values()),case=min(ds,key=ds.get),
                best=max(ds.values()),at=max(ds,key=ds.get),omit=donors[q],drop=without[q],improved=sum(x>0 for x in ds.values()),
                worse=sum(x<0 for x in ds.values())))
        for k in ('s1','s2','seconds'):
            sec=[r[k]for r in one];rel=[v/by[x,'P'][k]for v,x in zip(sec,ids)]
            timing.append(dict(method=m,order=k,sum=sum(sec),mean=st.mean(sec),median=st.median(sec),
               p95=sorted(sec)[math.ceil(.95*len(sec))-1],max=max(sec),at=ids[sec.index(max(sec))],ratio=sum(sec)/sum(by[x,'P'][k]for x in ids),
               maxP=max(rel),where=ids[rel.index(max(rel))],over=sum(v>20 for v in rel)))
    table('STRATA',summary);table('PAIRED',compare);table('RESIDENT',timing)
    print([(u['method'],round(u['hp'],3),u['rawWins'],u['edits'])for u in summary if u['cell']=='equal'])
    print([(u['ref'],*[round(u[k],3)for k in ('delta','lower','upper','winDelta','drop')])for u in compare if u['arm']=='N2'])
    print([(u['method'],round(u['sum'],2),round(u['maxP'],2))for u in timing if u['order']=='seconds'])
if __name__=='__main__':rating(data())
