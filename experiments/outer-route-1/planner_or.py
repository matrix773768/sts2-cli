"""Whole visible act only. No world-id, prior outcome, next map or search-tree input."""
from prepare_or import *
import numpy as np
from functools import lru_cache
from route_ref import solve,kernel
from bag_or import Pools
H=[.025,.10,.21,.34,.46,.58,.69,.79,.895,1.]
GRID=[H,[0.,1.,2.],[50.,140.,220.],[.70,.85,1.,1.18,1.40]]
PARAM=dict(grid=GRID,discount=.94,beta=[1.8,1.,.75],static=[1,.38,.18,.65,.25,.75,.65,180,.60,2],
           camp=[.76,.75],growth=[.09,1.,.55,.25,.10],after=[1.6,.7,.3,.8],v=[6.,24.,.7,1.4],
           pool='conditional public draw bag, exact visit-rank marginals for explicit fights',
           weak=[3,2],gold=[100,180],hp=[.50,.80],tie='base then native',phase_last_early=[8,24])
shape=tuple(map(len,GRID))
hp,pot,cash,rate=[v.reshape(-1) for v in np.meshgrid(*GRID,indexing='ij')]
def split(h,p,c,r):
    # One uniform for all four stochastic roundings. At most 5 points, exact 1-D expectations.
    dims=np.broadcast_arrays(h,p,c,r)
    v=np.stack([np.interp(z,axis,np.arange(len(axis))) for z,axis in zip(dims,GRID)],axis=-1)
    n=np.floor(v).astype(np.intp)
    frac=v-n
    strides=np.asarray([45,15,5,1],dtype=np.intp)
    order=np.argsort(-frac,axis=-1,kind='stable')
    cuts=np.take_along_axis(frac,order,axis=-1)
    lo=np.sum(n*strides,axis=-1,keepdims=True)
    hi=lo+np.cumsum((cuts>0)*strides[order],axis=-1)
    idx=np.concatenate([lo,hi],axis=-1)
    mass=-np.diff(cuts,axis=-1,prepend=1.,append=0.)
    return idx,mass
def interpolate(v,h,p,c,r):
    i,m=split(h,p,c,r)
    return float((m*v[i]).sum())
def recover(h,m):
    return (h+np.floor(.8*(m-h)+1.e-9))/m
def terminal(act,m):
    if act==2:return np.ones_like(hp)
    return np.exp(-1.6*(rate-1.))*(.7+.3*recover(hp*m,m))
def relative(pred,anchor):
    n=anchor['n']
    return float(np.clip(1+(pred-anchor['mean'])/(anchor['mean']+6.)*n/(n+24.),.7,1.4))
def centered(r,g,base):
    return np.clip(r*np.exp(-.09*(g-base)),.70,1.40)
def survival(d,r):return (1.-d)**r
def matched(p,opts,legal,mask,base):
    if len(opts)!=2 or p['hp']==p['max']:return base,'full-or-unavailable'
    if [x['id'] for x in opts]!=[i for i in range(len(legal)) if i!=mask]:return base,'extra'
    if not all(o['projection'] for o in opts):return base,'no-projection'
    heal=p['hp']/p['max']<(.76 if p['act']==1 else .75)
    ids=[o['id'] for o in opts if (o['projection']['hp']>p['hp'])==heal]
    return (ids[0] if len(ids)==1 else base),'matched'
def static(p,nodes,roots):
    low=2*max(0.,.6-p['hp']/p['max'])
    score={'Shop':.65*min(p['gold']/180,1.),'Treasure':.75,'RestSite':.65+low,
           'Elite':1.-low,'Unknown':.25,'Boss':0.}
    @lru_cache(None)
    def best(i):
        (_,y),typ,children=nodes[i]
        assert children or typ=='Boss'
        room=(.18 if y>8 else .38) if typ=='Monster' else score[typ]
        return room+.94*max((best(j) for j in children),default=0.)
    return [best(i) for i in roots]
class Planner:
    def __init__(self,version):
        self.table=load(U/(version+'.json'))['tables']
        self.ref=load(U/'anchors.json')['models']
        self.model=load_v()
        self.pools=Pools(self.table,load(U/'tags.json')['tags']) if (U/'tags.json').exists() else None
        self.begin()
    def begin(self):
        self.cache={}
        self.memos={}
    def modifiers(self,p,g,boss):
        names=sorted(self.table[g+'1']['laws']['Elite'])+[boss]
        r,nets=self.model
        public=r.public8(p,'N')
        key=sig([names,public])
        if key not in self.cache:
            a=evaluate(r,nets,[(public,e) for e in names]).mean(1)
            self.cache[key]={e:float(y) for e,y in zip(names,a)}
        corr={}
        for e,pred in self.cache[key].items():
            for t in ('0','1'):
                k=e+'@'+t
                if k in self.ref:corr[k]=[relative(pred,self.ref[k]),pred,self.ref[k]['n']]
        return corr
    def law(self,g,t,k,boss,cap,cor,mix=None):
        z=self.table[g+str(t)]
        tab=z['laws'][k]
        if k=='Boss':tab={boss:tab[boss]}
        names=sorted(tab) if mix is None else [e for e,w in mix]
        corr=[cor.get(e+'@'+str(t),[1.])[0] for e in names]
        key=(g,t,k,tuple(names),cap,tuple(corr),mix)
        if key in self.memos:return self.memos[key]
        n=sum(v['all_n'] for v in tab.values())
        weights=np.asarray([tab[e]['n']+25*tab[e]['all_n']/n+1 for e in names])
        if mix is not None:weights=np.array([w for e,w in mix])
        weights/=weights.sum()
        cell=(np.searchsorted([100.,180.],cash,side='right') if k=='Shop' else
              2*np.searchsorted([.5,.8],hp,side='right')+(pot>=1))
        iw=[];mw=[]
        for e,b,w in zip(names,corr,weights):
            cached=(g,t,k,e,cap,b)
            if cached in self.memos:
                i,m=self.memos[cached]
                iw.append(i)
                mw.append(m*w)
                continue
            cells=tab[e]['cells']
            scale=rate*b
            live=survival(np.asarray([v[1] for v in cells])[cell],scale)
            loss,dp,dg,gain=np.asarray([v[2] for v in cells])[cell].transpose(2,0,1)
            health=hp[:,None]-np.maximum(loss,0)*scale[:,None]-np.minimum(loss,0)
            growth=rate[:,None] if k=='Boss' else centered(rate[:,None],gain,z['center'])
            i,m=split(health,np.clip(pot[:,None]+dp,0,cap),np.maximum(0,cash[:,None]+dg),growth)
            iw.append(i.reshape(len(hp),-1))
            mass=live[:,None]*np.array([.5,.35,.15])
            mat=(m*mass[:,:,None]).reshape(len(hp),-1)
            self.memos[cached]=(iw[-1],mat)
            mw.append(mat*w)
        out=kernel(np.concatenate(iw,1),np.concatenate(mw,1))
        self.memos[key]=out
        return out
    def camp(self,g,t,m):
        key=(g,t,'camp',m)
        if key not in self.memos:
            base=self.table[g+str(t)]['center']
            self.memos[key]=[kernel(*split(hp+heal,pot,cash,centered(rate,gain,base)))
                             for heal,gain in ((int(.30*m)/m,0.),(0.,.55))]
        return self.memos[key]
    def dynamic(self,p,nodes,opt,boss,cor,beta,camp,seen):
        a=p['act'];g=region(a,p['region']);m=p['max']
        remain=max(0,(3 if a==1 else 2)-p['monster_visits'])
        graph={}
        dist=self.pools.mixture(p,seen) if seen is not None else None
        # No mixtures from earlier maps or roots are reused across decisions.
        self.memos={k:v for k,v in self.memos.items() if len(k)!=7}
        def visit(i,jj,ee):
            u=(i,jj,ee)
            if u in graph:return u
            (_,y),k,children=nodes[i]
            assert bool(children)==(k!='Boss'),(i,k)
            t=int(y>8)
            mix=None
            if k=='Monster':
                k='Weak' if jj<remain else 'Normal'
                if dist:mix=dist[k][jj if k=='Weak' else jj-remain]
                jj+=1
            elif k=='Elite':
                if dist:mix=dist[k][ee]
                ee+=1
            choices=self.camp(g,t,m) if k=='RestSite' else [self.law(g,t,k,boss,p['belt'],cor,mix)]
            graph[u]=([visit(j,jj,ee) for j in children],choices)
            return u
        if camp:
            i,=[j for j,z in enumerate(nodes) if z[0]==p['pos'] and z[1]=='RestSite']
            roots=nodes[i][2]
        else:roots=[o['node'] for o in opt]
        r=[visit(i,0,0) for i in roots]
        v,_=solve(graph,r,terminal(a,m),beta)
        if camp:
            further=v.max(axis=0)
            center=self.table[g+str(phase(a,p['floor']))]['center']
            return [interpolate(further,x['projection']['hp']/m,len(p['potions']),p['gold'],
                centered(1.,0. if x['projection']['hp']>p['hp'] else .55,center)) for x in opt]
        return [interpolate(row,p['hp']/m,len(p['potions']),p['gold'],1.) for row in v]
    def decide(self,arm,q):
        p=q['public'];d=q['decision'];base=d['base'];opts=d['candidates']
        meta=dict(step=q['step'],kind=d['kind'],base=base,choice=base,reason='base')
        def done(n,reason):
            meta.update(choice=n,reason=reason)
            return n,meta
        if q['after']:return done(base,'after')
        if len(opts)<2:return done(base,'single')
        camp=d['kind']=='rest'
        if camp:
            if arm in ('C','G'):return done(*matched(p,opts,q['legal'],q['mask'],base))
            if p['hp']==p['max']:return done(base,'full')
            if len(opts)!=2 or not all(x['projection'] for x in opts):return done(base,'unsupported')
            if sum(x['projection']['hp']>p['hp'] for x in opts)!=1:return done(base,'no-heal')
        elif arm=='C':return done(base,'base')
        if arm=='G':
            scores=static(p,q['nodes'],[x['node'] for x in opts])
        else:
            if not q['boss']:return done(base,'no-visible-boss')
            cor={}
            if arm[0]=='V':
                cor=self.modifiers(p,region(p['act'],p['region']),q['boss'])
                meta['relative']=cor
            scores=self.dynamic(p,q['nodes'],opts,q['boss'],cor,PARAM['beta'][int(arm[1])-1],camp,q.get('seen'))
        assert np.isfinite(scores).all()
        meta['scores']=scores
        ids=[o['id'] for o,s in zip(opts,scores) if s==max(scores)]
        return done(base if base in ids else ids[0],'planned')
