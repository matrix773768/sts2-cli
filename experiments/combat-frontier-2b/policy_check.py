"""Paired first-comparison probe, all declared plans and shared continuation draws."""
from policy_run import *
from learn import block,hp,price,summary,record,np,pick
ARMS=['own','shared','plain','pool','flat']
def raw(g,m,label='r8all'):
    j=g['j']
    obj=data(f'{label}/{m}-{j}.gz')
    assert obj['r']==g['r']
    u=point(obj['result'],g['at'])
    assert strip(u)==g['prior']and u['resource']['committed']==g['paths'][0]
    z=u['resource']
    assert z['original']==g['ix'][0]and sorted(z['indices'])==sorted(g['ix'])
    q=np.array(z['rolls'],dtype=float)[[z['indices'].index(k)for k in g['ix']]].T
    return z,q
def probe(label):
    pre=data('recheck/'+label+'.gz')
    mtx=[];candidates=[];picks=collections.defaultdict(list);work=[]
    for j,g in enumerate(pre['cases']):
        h=block(label,pre,j);truth=hp(h).mean(axis=0)
        entry,y=raw(g,'own')
        for i,t in enumerate(truth):
            candidates.append(dict(j=j,cell=g['r']['cell'],a=i,orig=g['ix'][i],hp=t,win=hp(h>0)[:,i].mean()))
        for m in ARMS:
            z,q=raw(g,m)
            assert all(entry[k]==z[k]for k in ['indices','guard7','future'])
            if m=='plain':
                p,b=raw(g,'own','r7all')
                np.testing.assert_array_equal(q,b)
                def evidence(a):
                    z=a['guard7']
                    return z['need'],z['skip'],[v[:4]+v[5:]for v in z['evidence']]
                assert evidence(p)==evidence(entry)
            d=hp(q);e=hp(q>0)
            for idx in range(len(g['ix'])):
                candidates[idx-len(g['ix'])].update({m:d[:,idx].mean(),m+'_win':e[:,idx].mean()})
            u=d+20*e
            for how,a in [('raw',pick(u)),('hp',pick(d)),('guard',pick(u,.45,.48)),('chosen',g['ix'].index(z['challenger']))]:
                x=record(g,a,h);meth=m+'_'+how
                picks[meth].append(x);mtx.append(dict(x,method=m,quote=d[:,a].mean(),win=e[:,a].mean()))
            weight=np.array([v[3]+v[4]for v in z['alloc']]).sum(axis=0)
            work.append(dict(j=j,arm=m,steps=z['steps'],diff=int(np.sum(q!=y)),n=q.size,
                **dict(zip(['trades','raise','lower','focus','mapped','surfaces','adjusted'],weight))))
    out=[]
    for m,v in picks.items():
        r=summary(v,dict(method=m));out.append(r)
        print(m,*[round(r[k],4)for k in ('changed','found','mistaken','hp','hp_l','hp_h','win')])
    base='POLICY-'+label.upper()
    for suffix,items in [('WORK',work),('SUMMARY',out),('SITES',mtx),('MENU',candidates)]:
        save(DOC/(base+'-'+suffix+'.csv'),items)
if __name__=='__main__':probe(sys.argv[1])
