"""Rebuild the candidate-specific prices' contrasts and compare on the same promises."""
from pulse_run import *
from learn import block,hp,price,summary,record,np
def values(meta,g,c):
    src=meta['resource'];assert strip(meta)==g['prior'] and src['actual']==meta['best']
    if 'parts'not in src:return
    ix=src['indices']
    assert ix[0]==meta['best']and sorted(ix)==sorted(g['ix'])
    q=np.array(src['quotes']);roll=np.array(src['rolls'],dtype=float)
    m=len(ix)
    assert q.shape==(m,c['hands'],6)and roll.shape==(m,c['pilot'])
    val=q[1:]-q[:1]
    reward=roll+(roll>0)*c['win']
    y=reward[1:]-reward[:1]
    def extend(x):return np.concatenate([np.zeros_like(x[:1]),x])
    gains=extend(np.concatenate([val.mean(axis=1),y.mean(axis=1)[:,None]],axis=1))
    error=extend(np.concatenate([val.std(axis=1,ddof=1)/len(q[0])**.5,(y.std(axis=1,ddof=1)/len(roll[0])**.5)[:,None]],axis=1))
    np.testing.assert_allclose(src['parts'],np.stack([gains[1:],error[1:]],axis=2),atol=1.e-6)
    grades=np.zeros_like(gains)
    for i in range(1,m):
        j=ix[i]
        prior=meta['options'][j][1]-meta['options'][ix[0]][1]
        extra=float(meta['options'][j][2]<0 and j!=0)*c['extra']
        w=c['weight']
        raw=w*gains[i]+(1-w)*gains[i,-1]
        spread=w*error[i]+(1-w)*error[i,-1]
        net=raw+c['prior']*prior-c['pilot_z']*(c['margin']+c['z']*spread+extra)
        np.testing.assert_allclose([raw[0],spread[0],net[0]],src['gain'][i-1],atol=1.e-6)
        grades[i]=np.where(raw>0,net,-1)
    assert ix[np.argmax(grades[:,0])]==src['challenger']
    perm=[ix.index(i)for i in g['ix']]
    return gains[perm],error[perm],grades[perm],np.array(src['hits'])[perm],np.array(roll)[perm]
def inspect(version,j,g):
    v=data(f'{version}/own-{j}.gz')
    assert v['r']==g['r']
    y=v['result']
    assert y['tape']==old('anchor/T',v['r'])['tape']
    u=point(y,g['at'])
    if 'resource'not in u:return
    return values(u,g,v['cfg']['rule'])
def main(label,suffix=False):
    safe()
    pre=data('recheck/'+label+'.gz')
    jpre=pre
    if label=='deep':
        jpre=data('recheck/early.gz')
        assert pre['cases']==jpre['cases']
    cells=[];rows0=[];picks=collections.defaultdict(list)
    for j,g in enumerate(pre['cases']):
        anchor=g['j']
        q=inspect('r7all' if suffix else ('r6all'if label!='mid'else 'r6m'),anchor,g)
        if q is None:continue
        h=block(label,pre,j)
        if label=='deep':h=np.vstack([block('early',jpre,j),h])
        diff=hp(h);truth=diff.mean(axis=0)
        gains,err,grade,hits,rolls=q
        for a,orig in enumerate(g['ix']):
            z=dict(j=anchor,position=a,original=orig,mobs=len(point(data('r6all/own-'+str(anchor)+'.gz')['result'],0).get('resource',{}).get('enemy',[]))
                if label!='mid' and g['at']==0 else -1,turn=g['turn'],cell=g['r']['cell'],n=len(h),hp=truth[a],se=diff[:,a].std(ddof=1)/len(h)**.5,
                win=hp(h>0)[:,a].mean(),plainHP=hp(rolls.T)[:,a].mean(),t1=hits[a,:,0].mean(),enemies=hits[a,:,1].mean(),
                due=hits[a,:,2].mean(),focus=(hits[a,:,3]>0).mean(),tied=(hits[a,:,4]>0).mean())
            for k,m in enumerate(MODES):
                z.update({m:gains[a,k],m+'_se':err[a,k],m+'_net':grade[a,k]})
            cells.append(z)
        for k,arm in enumerate(MODES):
            for name,x in [('raw',gains[:,k]),('screen',grade[:,k])]:
                a=int(np.argmax(x))
                method=arm+'_'+name
                base=record(g,a,h)
                base.update(quote=gains[a,k],se=err[a,k],sign=int(x[a]>0),score=x[a])
                picks[method].append(base)
                rows0.append(dict(method=method,**base))
    report=[]
    for m,v in picks.items():
        row=summary(v,dict(method=m))
        report.append(row)
        print(m,*[round(row[k],3)for k in ('eligible','changed','found','mistaken','hp','hp_l','hp_h','win')])
    pre=('EXTEND-' if suffix else 'PULSE-')+label.upper()
    for suffix,x in zip(('MENU','ROOT','SUMMARY'),(cells,rows0,report)):save(DOC/f'{pre}-{suffix}.csv',x)
if __name__=='__main__':main(sys.argv[1],'suffix'in sys.argv)
