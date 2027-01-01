"""Fixed comparisons are about signed selections. No best-of-priced action is used."""
from settle12 import *
def scores():
    plan=read(W/'confirmed.json');ini=read(W/'choices.json')
    assert ini['confirm']==digest(W/'confirmed.json')
    tasks=read(W/'tasks/fixed.json')
    by={z['root']:z for z in read(W/'common/fixed.gz')}
    assert set(plan['fixed'])==set(by)
    view=Panel(plan['fixed'],True);view.archive('fixed')
    selected=[];priced=[];details=[];noise=[]
    arms=read(B/'gatebook.json')['fixed']
    for i,r in enumerate(tasks):
        root=r['root'];x=by[root];a=r['actions'];words=r['words']
        assert i==r['i']and len(a)==len(set(map(tuple,words)))
        assert set(a)==set(r['picks'].values())|{r['nearest'],r['random']}
        assert r=={k:v for k,v in x.items()if k!='same'}
        t=read(W/f'capture/fixed/{root}.gz')
        assert t['i']==i
        alias={j:sig([root,w])for j,w in zip(a,words)}
        for m,act in r['picks'].items():
            assert act==t['records'][m]['pick']==t['records'][m]['stage']['pick']
            selected.append(dict(root=root,donor=r['donor'],cell=r['cell'],method=m,action=alias[act],idx=act))
        def fetch(group):
            p=read(W/f'proof/{group}/{root}.gz')
            assert p['r']['words']==words
            vals={j:[] for j in a};mask={j:set()for j in a}
            for z in sorted(p['rows'],key=lambda z:z['world']):
                j=a[z['a']]
                vals[j].append(z['hp']);mask[j].add(z['key'])
                if group=='fixed':
                    priced.append(dict(root=root,action=alias[j],world=z['key'],hp=z['hp'],win=int(z['hp']>0),idx=j,payment=z['payment'],proof=z['proof']))
            assert len({tuple(sorted(v))for v in mask.values()})==1
            assert all(len(mask[j])==len(vals[j])==p['r']['cols'] for j in a)
            return vals,mask
        vals,mask=fetch('fixed')
        z0=r['picks']['Plan']
        if i<8:
            extra,mx=fetch('dense')
            assert not mx[z0]&mask[z0]
            for j in a:
                if j!=z0:
                    small=np.subtract(vals[j],vals[z0]);big=np.subtract(extra[j],extra[z0])
                    noise.append(dict(root=root,j=j,base=z0,d16=float(small.mean()),d32=float(big.mean()),
                        se16=float(small.std(ddof=1)/4),se32=float(big.std(ddof=1)/math.sqrt(32))))
        per={}
        for m in x['same']:
            f=x['same'][m];c=f['c'];values=f['values']
            ramp=[]
            for j in a:
                if j==z0:continue
                delta=float(np.mean(vals[j])-np.mean(vals[z0]))
                df=lambda v:None if v[j]is None or v[z0]is None else v[j]-v[z0]
                ramp.append([j,delta,df(c),df(values)])
            obs=dict(first=f['first'],base=f['provisional'],shared=f['pick'],differences=ramp)
            if m in arms:
                j=r['picks'][m];p=t['records'][m]['stage'];raw=np.array(vals[j])
                hp=raw.mean();wins=(raw>0).mean()
                change=raw-np.array(vals[z0])
                obs.update(online=j,hp=hp,win=wins,delta=float(change.mean()),rescue=int(sum((raw>0)&(np.array(vals[z0])==0))),
                    lost=int(sum((raw==0)&(np.array(vals[z0])>0))),checked=p['focus'],reason=p['reason'],
                    eligibility=len(c)>1,visits=p['steps'][0]['cCount'],stages=len(p['steps']),
                    passed=j!=0,applied=int(j in a),replay=vals[j])
            per[m]=obs
        details.append(dict(root=root,picks=per,donor=r['donor'],near=r['nearest'],random=r['random']))
    index={r['root']:r['picks']for r in details}
    per={};comp={}
    def get(name,field):return np.asarray([index[k][name][field]for k in view.keys])
    for m in details[0]['picks']:
        d={}
        for col in ('first','base','shared'):
            d[col]=int(sum(get(m,col)!=get('Plan',col)))
        gaps=[t for r in details for t in r['picks'][m]['differences']]
        for column,name in ((2,'C1'),(3,'common')):
            d[name]=stats([abs(a[column]-a[1])for a in gaps if a[column]!=None])
        if m in arms:
            gain=get(m,'delta')
            diff=get(m,'online')!=get('Plan','online')
            d.update(hp=view.view(get(m,'hp')),win=view.view(get(m,'win')),delta=view.view(gain),changes=int(sum(diff)),
                conditional=interval(gain[diff],[details_[1]for details_ in ((k,plan['fixed'][k][0])for k,w in zip(view.keys,diff)if w)])if diff.any()else None,
                passed=int(sum(get(m,'passed'))),available=int(sum(get(m,'eligibility'))),reached=int(sum(get(m,'visits')>0)),
                rescue=int(sum(get(m,'rescue'))),lost=int(sum(get(m,'lost'))),
                focus=sum(index[k][m]['checked']!=index[k]['Plan']['checked']for k in view.keys),
                useful=int(sum(gain>0)),costly=int(sum(gain<0)),severe=int(sum(gain<=-5)),worst=[view.keys[int(gain.argmin())],float(gain.min())])
            print(m,d['delta'],d['changes'],d['useful'],d['costly'])
            for l in arms:
                if m==l:continue
                u=get(m,'hp')-get(l,'hp');s=get(m,'online')!=get(l,'online')
                comp[m+'-'+l]=dict(delta=view.view(u),wins=view.view(get(m,'win')-get(l,'win')),diff=int(s.sum()),
                     severe=int(sum(u<=-5)),conditional=float(u[s].mean())if s.any()else None,
                     sensitivity=[float(min(view.loo@u)),float(max(view.loo@u))],best=[view.keys[int(u.argmax())],float(u.max())],
                     worst=[view.keys[int(u.argmin())],float(u.min())])
        per[m]=d
    table('picks',selected);table('tickets',priced)
    save(W/'stat/fixed.gz',dict(actions=details,scores=per,comparisons=comp,dense=noise))
if __name__=='__main__':scores()
