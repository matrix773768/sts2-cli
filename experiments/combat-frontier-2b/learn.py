"""DEV only. Compare independent action columns, fixed unscreened enrollment."""
from scope_read import *
def load_arm(g,arm):
    if arm=='T':
        return np.array(g['prior']['grid'])[g['ix']].T,0,0
    raw=data(f"r5all/{arm}-{g['j']}.gz")['result']
    u=point(raw,g['at']);assert strip(u)==g['prior']
    r=u.get('resource',{})
    if 'rolls'not in r:return None,None,None
    assert r['original']==g['ix'][0]and sorted(r['indices'])==sorted(g['ix'])
    grid=np.array(r['rolls'])[[r['indices'].index(j)for j in g['ix']]].T
    v=g['ix'].index(r['challenger'])
    yes=r['outcome']and r['outcome'][0]>0 and r['outcome'][2]>0
    return grid,v,v if yes else 0
def block(label,pre,j):
    g=pre['cases'][j]
    h=np.array([[v['settled']for v in recv(label,pre,j,k)['runs']]for k in range(pre['n'])])
    return h
def hp(h):
    v=h.astype(float)
    return v-v[:,:1]
def price(h):return hp(h)+46*hp(h>0)
def pick(arr,x=0.,y=0.):
    v=arr.mean(axis=0)-x-y*arr.std(axis=0,ddof=1)/len(arr)**.5
    v[0]=0
    return int(np.argmax(v))
def trials(y,actual,point=0):
    q=hp(y);h=hp(actual);s=price(y);z=price(actual)
    yield 'same_hp',pick(h)
    yield 'same_util',pick(z)
    yield 'T',0
    yield 'hp',pick(q)
    yield 'guard',pick(q,.55,.45)
    yield 'utility',pick(s)
    yield 'safe',pick(s,.55,.45)
def summary(t,sel):
    donors=sorted({r['i']for r in dev()})
    weights=np.random.default_rng(781061).multinomial(len(donors),np.ones(len(donors))/len(donors),9999)
    b=np.zeros((len(donors),6))
    for r in dev():b[donors.index(r['i']),0]+=1
    for r in t:b[donors.index(r['i']),1:]+=[r[k]for k in ('delta','net','utility','plus','minus')]
    boot=weights@b
    out=dict(sel,eligible=len(t),changed=sum(r['chosen']>0 for r in t),found=sum(r['delta']>0 for r in t),
             mistaken=sum(r['delta']<0 for r in t),stable=sum(r['delta']==0 for r in t))
    for x,m in enumerate(('hp','win','use','pos','neg'),1):
        out[m]=b[:,x].sum()/47
        out[m+'_l'],out[m+'_h']=np.quantile(boot[:,x]/boot[:,0],[.025,.975])
    return out
def record(g,j,z):
    h=hp(z)[:,j];net=hp(z>0)[:,j]
    return dict(j=g['j'],i=g['r']['i'],cell=g['r']['cell'],chosen=j,delta=h.mean(),net=net.mean(),
        utility=h.mean()+46*net.mean(),plus=np.maximum(h,0).mean(),minus=np.maximum(-h,0).mean())
def compare(deep):
    safe()
    first=data('recheck/early.gz')
    methods=['T','plain','fixed','pooled','split']
    if deep:
        late=data('recheck/deep.gz');assert late['cases']==first['cases']
    table=collections.defaultdict(list);menu=[];root=[]
    for j,g in enumerate(first['cases']):
        h=block('early',first,j)
        if deep:h=np.vstack([h,block('deep',late,j)])
        if deep:
            for n in (4,8,12,24,48,72):
                for m,k in trials(h[:n],h[-24:]):
                    table[n,m].append(record(g,k,h[-24:]))
        for a in range(len(g['ix'])):
            t=hp(h)[:,a]
            menu.append(dict(j=j,choice=a,turn=g['turn'],n=len(h),hp=t.mean(),se=t.std(ddof=1)/len(h)**.5,
                win=hp(h>0)[:,a].mean(),score=price(h)[:,a].mean(),first=t[:24].mean(),last=t[-24:].mean(),
                sd_first=t[::2].mean(),sd_second=t[1::2].mean()))
        forecast={}
        for m in methods:
            y,k,l=load_arm(g,m)
            if y is None:continue
            assert (y>=0).all()
            d=hp(y);s=price(y)
            forecast[m]=s.mean(axis=0)
            for idx in range(len(g['ix'])):
                row=menu[idx-len(g['ix'])]
                row[m+'_hp']=d[:,idx].mean();row[m+'_score']=s[:,idx].mean()
            for label,ix in [('nom',k),('test',l),('hp',pick(d)),('util',pick(s)),('guard',pick(s,.55,.45))]:
                table[0,m+'_'+label].append(record(g,ix,h))
        if all(m in forecast for m in methods):
            x=forecast['split']
            for m,y in forecast.items():
                f=lambda v:np.mean(np.abs(price(h).mean(axis=0)[1:]-v[1:]))
                root.append(dict(j=j,method=m,width=len(y),mae=f(y),corr_abs=np.mean(abs(x[1:]-y[1:])),
                    same=int(np.argmax(x)==np.argmax(y)),gap=abs(np.max(x)-np.max(y))))
    prefix='DEEP' if deep else 'CAL'
    out=[];sites=[]
    for (n,m),t in table.items():
        sel=dict(train=n,method=m,eval=24 if n or not deep else 96)
        out.append(summary(t,sel))
        sites.extend(dict(sel,**r)for r in t)
    fields=list(dict.fromkeys(k for r in menu for k in r))
    save(DOC/(prefix+'-CANDIDATES.csv'),[{k:r.get(k,'')for k in fields}for r in menu])
    save(DOC/(prefix+'-ROOT.csv'),root)
    save(DOC/(prefix+'-GAINS.csv'),out)
    save(DOC/(prefix+'-SITES.csv'),sites)
    for m in methods:
        part=[r for r in root if r['method']==m]
        print(m,len(part),sum(r['same']for r in part),round(mean(r['mae']for r in part),3),round(mean(r['corr_abs']for r in part),3))
    for r in out:
        if r['method'].endswith(('_hp','_test'))or r['method']in ('hp','guard','utility','safe'):
            print(r['train'],r['method'],r['changed'],*[round(r[k],3)for k in ('hp','hp_l','hp_h','win')])
if __name__=='__main__':compare('deep'in sys.argv)
