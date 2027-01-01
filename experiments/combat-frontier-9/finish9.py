"""Statistical reader for the two passes. No actor or simulator imports."""
from f9 import *
import numpy as np
import orjson
def get(p):return orjson.loads(gzip.decompress(p.read_bytes())if p.suffix=='.gz'else p.read_bytes())
ARMS=('P','T','Plan','Joint','Both','Add10')
def data():
    verify('FINAL');pan=get(H/'confirm.gz');order=[];times={};out=[];paths=[];versus=[]
    for index,tag in enumerate(('forward','backward')):
        diary=get(H/'matches'/tag/'order.json')
        assert diary['arms']==list(ARMS)and diary['reverse']==bool(index)
        assert len(diary['order'])==len(pan)*6
        for k,(n,i,m,offset,elapsed,r)in enumerate(diary['order']):
            assert k==n and r[0]==pan[i][0]['id'] and r[1]==m
            if index:assert order[-1-n]==(i,m)
            else:order.append((i,m))
            times[tag,r[0],m]=r
    for r,b in pan:
        name=r['id'];proof=get(W/'review'/(name+'.gz'))
        assert len(proof['rows'])==6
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
               swaps=counts.get('rerank',0),share=row['shared']))
        plan,joint=[holds[x]for x in ['Plan','Both']]
        off=holds['Joint']
        changed=0;common=0;sameMenu=0;key=-1
        for a0,a1 in zip(off['search_log'],joint['search_log']):
            if a0['step']!=a1['step']:break
            step=a0['step']
            if off['tape'][:step]!=joint['tape'][:step]:break
            left,right=[x['f6'].get('result7',{}) for x in (a0,a1)]
            common+=1
            if 'join8'in right or 'join8'in left:
                assert 'join8'in left and 'join8'in right
                assert a0['f6']['offer']['words']==a1['f6']['offer']['words']
                assert left['values']==right['values'] and left['join8']['previous']==right['join8']['previous']
                sameMenu+=1
                if left['pick']!=right['pick']:
                    key=step;changed=1;break
        if not changed:assert off['tape']==joint['tape']
        versus.append(dict(id=name,donor=r['donor'],cell=r['cell'],common=common,menu=sameMenu,move=changed,step=key,
            real=int(off['tape']!=joint['tape']),delta=joint['settled'][0]['hp']-off['settled'][0]['hp']))
        for l in joint['search_log']:
            q=l['f6'];a=q.get('result7',{});change=a.get('join8')
            if not change or change['previous']==a['pick']:continue
            j=l['step'];i=change['previous'];k=a['pick']
            same=joint['tape'][:j]==plan['tape'][:j]
            if same:
                old=next(x for x in plan['search_log']if x['step']==j)['f6']
                assert old['offer']['words']==q['offer']['words'] and old['pick']==i
                assert old['result7']['values']==a['values']
            paths.append(dict(id=name,cell=r['cell'],donor=r['donor'],prefix=int(same),j=j,turn=l['turn'],before=i,after=k,
                preHP=a['values'][k]-a['values'][i],combined=change['differences'][str(k)],first=int(q['offer']['words'][i][0]!=q['offer']['words'][k][0]),
                fullDelta=joint['settled'][0]['hp']-plan['settled'][0]['hp']))
        if not_changed(name,paths):assert joint['tape']==plan['tape']
        for row in paths:
            if row['id']==name:row['tapeChanged']=int(joint['tape']!=plan['tape'])
        if joint['tape']==plan['tape']and not not_changed(name,paths):
            # A longer commitment can replay the same primitives as two
            # consecutive decisions. It still changes the decision boundary.
            assert [l['step']for l in joint['search_log']]!=[l['step']for l in plan['search_log']]
    assert len(times)==len(out)*2
    table('VERSUS',versus);table('FIGHTS',out);table('SWITCH',paths)
    return out
def not_changed(name,paths):return not any(r['id']==name for r in paths)
def rating(raw):
    donors=sorted({r['donor']for r in raw});n=len(donors);assert n==51
    ids=sorted({r['id']for r in raw})
    by={(r['id'],r['method']):r for r in raw}
    assert len(raw)==len(by)==len(ids)*6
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
    sample=rng.integers(n,size=(20000,n));w=np.array([np.bincount(a,minlength=n)for a in sample])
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
            if i==j or (m not in ('Both','Joint') and b not in ('P','T')):continue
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
    print([(u['ref'],*[round(u[k],3)for k in ('delta','lower','upper','winDelta','drop')])for u in compare if u['arm']=='Both'])
    print([(u['method'],round(u['sum'],2),round(u['maxP'],2))for u in timing if u['order']=='seconds'])
if __name__=='__main__':rating(data())
