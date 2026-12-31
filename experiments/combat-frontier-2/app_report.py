"""All matched groups. Physical start weights, actual complete segments and cluster-level uncertainty."""
from applications import *
import numpy as np
B=9999
def ci(x):return tuple(float(z)for z in np.quantile(x,[.025,.975]))
def whole(i,a):
    xs=[];edges=nodes=0
    for r in roots(i,a):
        hp=r['root'].split('.')[1]
        stem=W/f'{"app" if i else "tdev"}-{i}-{a}-{hp}'
        m=read(stem.with_suffix('.menu'))
        audit=read(stem.with_suffix('.audit'))
        assert digest(stem.with_suffix('.menu.gz'))==m['sha']
        assert m['nodes']==audit['n'] and m['gap']==audit['gap']
        assert F(m['gap'])==F(audit['weighted'])-F(r['lower'])==F(m['miss'])+F(m['rank'])
        edges+=audit['edges'];nodes+=m['nodes']
        xs.append((F(r['weight']),m))
    def avg(k):return sum(p*F(m[k])for p,m in xs)
    [c]=[x for x in rows(D/'APP-C.csv')if int(x['i'])==i and int(x['a'])==a and x['name']=='C21']
    opt=ref(i,a)
    assert abs(float(c['ref'])-float(opt))<1e-9 and not float(c['mass'])
    assert float(c['R'])>-1e-8
    return dict(i=i,a=a,enc=r['enc'],deck=r['deck'],nodes=nodes,edges=edges,V=float(opt),
                T=float(avg('gap')+opt),T_R=float(avg('gap')),C=float(c['J']),C_R=float(c['R']),
                **{f'T_{k}':float(avg(k))for k in ('miss','rank','fixed','broken','visits','edited')},
                on_T_net=float(avg('fixed')-avg('broken')),T_R_exact=str(avg('gap')))
def historical(i,a):
    old=[x for x in rows(W/'oldP.csv')if int(x['i'])==i and int(x['a'])==a]
    new=rows(W/f'single-{i}-{a}.csv')
    hist=rows(W/f'menu-P-{i}-{a}.csv')
    observed=[u for g in json.load(gzip.open(key(i,a)))if g['arm']=='P' for u in g['log']]
    assert len(observed)==len(hist)
    def classify(u):
        choice=u['selection']
        if u['pool']=='miss':return 'absent'
        if not u['complete']:return 'unknown'
        if not choice:return 'untraced'
        if choice[1]=='opt' and u['hit']=='miss':return 'execution'
        return 'ranking' if choice[1]=='miss' and choice[2] else 'other'
    assert len(new)==len(old)==(33 if i else 128)
    n=len(old)
    master=[]
    vals=[]
    for k,(x,y)in enumerate(zip(old,new)):
        assert x['master']==y['master'] and x['paid']==y['paid_P'] and y['hp']==x['root'].split('.')[1]
        master.append(x['master'])
        part=[z for z in hist if int(z['j'])==k]
        v=float(x['gap'])
        assert abs(sum(float(r['r'])for r in part)-v)<1e-9
        vals.append([float(y['paid_'+who])for who in 'PTC']+[v])
    def total(z):return sum(z)/n
    return master,np.array(vals).T,dict(n=n,T_segments=sum(int(y['segments'])for y in new),C_segments=sum(int(y['Csegments'])for y in new),
        P_segments=len(hist),P_available=total(float(y['r'])for y in hist if y['kind']=='complete'),
        **{'P_'+lab:total(float(F(u['lo']))for u in observed if classify(u)==lab)
           for lab in ('absent','unknown','untraced','execution','ranking','other')},
        P_fixed=total(max(0,float(y['r'])-float(y['z']))for y in hist),
        P_broken=total(max(0,float(y['z'])-float(y['r']))for y in hist))
def analyze():
    ready()
    cells=[];pairs=[];samples=collections.defaultdict(list)
    used=set()
    for i in [0,*zones]:
        ds=decks if i else [1,7,10]
        keyset=None;stats={};cost={};basecost={}
        for a in ds:
            m=whole(i,a)
            master,v,g=historical(i,a)
            if keyset is None:
                keyset=master
                assert used.isdisjoint(master)and len(master)==len(set(master))
                used.update(master)
                rng=np.random.default_rng(730158+i)
                n=len(master);boot=rng.multinomial(n,np.ones(n)/n,size=B)/n
                boot=np.concatenate([np.full((1,n),1/n),boot])
            assert master==keyset
            agg=v@boot.T
            cost[a]=dict(zip(('liveP','liveT','liveC','gapP'),agg))
            basecost[a]=m['V']
            for name in ('V','T','C'):
                cost[a][name]=np.full(B+1,m[name])
            for label,ar in cost[a].items():
                if label in ('V','C','T'):continue
                m[label]=ar[0];m[label+'_lo'],m[label+'_hi']=ci(ar[1:])
            stats[a]=dict(m,**g)
            cells.append(stats[a])
        for s,a,b in (matches if i else [(1,10,7)]):
            for label in ('V','T','C','liveP','liveT','liveC','gapP'):
                skip,left,right=[cost[k][label] for k in (s,a,b)]
                opt=basecost[b]-basecost[a]
                if label=='gapP':
                    da,db=left,right
                    skip,left,right=[v+basecost[k]for k,v in zip((s,a,b),(skip,left,right))]
                else:da,db=left-basecost[a],right-basecost[b]
                bias=da-db
                margin=right-left
                assert np.max(abs(opt-bias-margin))<1e-8
                lo,hi=ci(margin[1:]);dl,dh=ci(bias[1:])
                pairs.append(dict(i=i,skip=s,a=a,b=b,who=label,opt=opt,base_minus_a=skip[0]-left[0],base_minus_b=skip[0]-right[0],
                    b_minus_a=margin[0],margin_lo=lo,margin_hi=hi,D=bias[0],D_lo=dl,D_hi=dh,flip=int(opt*margin[0]<0),
                    direction_unknown=int(lo<=0<=hi),D_unclear=int(dl<=0<=dh or abs(bias[0])<1e-9),cost_if_flip=abs(opt)if opt*margin[0]<0 else 0))
                if i:samples[label].append(np.stack((np.abs(bias),bias,da,db)))
    summary=[]
    for k,g in samples.items():
        v=np.mean(g,axis=0)
        m=dict(who=k,matches=len(g),flips=sum(r['flip']for r in pairs if r['i'] and r['who']==k))
        for label,u in zip(('absD','D','a','b'),v):
            m[label]=u[0];m[label+'_lo'],m[label+'_hi']=ci(u[1:])
        summary.append(m)
        print(k,*(round(z[0],6)for z in v),m['flips'],ci(v[0][1:]))
    save(D/'APP-MENU.csv',cells);save(D/'APP-PAIRS.csv',pairs);save(D/'APP-TOTAL.csv',summary)
    subset=[x for x in cells if x['i']]
    for k in ('nodes','edges','n','T_segments','C_segments','P_segments','T_R','C_R','T_miss','T_rank','T_fixed','T_broken','gapP','P_available','P_absent','P_unknown','P_fixed','P_broken'):
        print(k,sum(x[k]for x in subset),statistics.mean(x[k]for x in subset))
if __name__=='__main__':analyze()
