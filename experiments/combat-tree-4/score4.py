"""World clustered estimates. Reference standard-library reader gets only the flat paid table."""
from match4 import *
import numpy as np
import paired4
M=['G','Glegacy','M0','D','Fd','E58','M50','S','Ftree']
N=['P','r','E58','M50','S']
def name(a,s):return a if a in ['G','Glegacy','E58','r','P']else a+str(s)
def stats(label):
    x=lock();phys=label=='native';arms=N if phys else M
    plan=x['data'][label]
    flat=[];byarm=defaultdict(list);dist=[];rows=[];grid=[];worlds=group(label)
    groups=defaultdict(list)
    for j,(i,k,t,w,e)in enumerate(plan):
        z=get(f'{label}/{j}.gz')
        assert z['entry']==e and z['world']==w and t==z['key'if phys else 't'] and z['i']==i
        games=z['games']
        assert set(games)==set(x['tags'if phys else 'arms'])
        for seed in SEEDS:
            item=dict(world=w,entry=e,condition=t,seed=seed)
            for a in arms:
                v=games[name(a,seed)]
                assert 'error'not in v,(label,i,a)
                if phys:
                    st='dead'if v['death']else 'win'
                    paid=v['loss'];drink=v['drink'];hp=v['settled']
                    assert (hp==0)==v['death']
                    cpu=v['clock']['cpu'];wall=v['clock']['wall'];ptime=games['P']['clock']['wall']/1e6
                    extra={}
                else:
                    st='ok'if check(v)else 'unresolved'
                    paid,_,_,drink=v['B'][0];hp=None;ptime=''
                    cpu=v['cpu'];wall=v['wall']
                    tr=v['T'];extra={col:sum(z[k0]for z in tr)for col,k0 in dict(menu=5,work=7,leaves=10,net=11,encoding=12,gen=13,menus=14,policy=16,nodes=23,abort=24).items()}
                    extra.update(steps=len(tr),caps=sum(z[9]==1 for z in tr),other=sum(z[9]>1 for z in tr))
                f=dict(**item,arm=a,status=st,paid=paid,drug=drink,ms=wall/1e6,p_ms=ptime)
                flat.append(f);byarm[a].append(dict(**f,i=i,k=k,hp=hp,cpu=cpu/1e6,**extra))
            if not phys and k==0:
                s=name('S',seed);ee=games['E58'];ss=games[s]
                d=tape(ee)[0]!=tape(ss)[0]
                assert d==(s in z['grid'])
                es,se=(z['grid'][s][v]for v in ['es','se'])if d else (ss,ee)
                a,b,c,h=[v['B'][0][0]for v in [ee,es,se,ss]]
                assert all(check(v)for v in [ee,es,se,ss])
                grid.append(dict(group=label,row=i,seed=seed,dissent=int(d),ee=a,es=b,se=c,ss=h,opening=.5*(a-c+b-h),suffix=.5*(a-b+c-h)))
    assert digest(OUT/f'lock/{label}.csv')==x['csv'][label]
    csvout(f'score/{label}.csv',flat)
    for a,g in byarm.items():
        for seed in [0]+SEEDS:
            y=[v for v in g if seed==0 or v['seed']==seed]
            wall=[v['ms']for v in y];h=max(y,key=lambda v:v['ms'])
            F=dict(group=label,arm=a,seed=seed or 'both',worlds=len(worlds),n=len(y),ok=sum(v['status']in ('ok','win')for v in y),dead=sum(v['status']=='dead'for v in y),
                paid=mean(v['paid']for v in y),drug=mean(v['drug']for v in y),wall=mean(wall),cpu=mean(v['cpu']for v in y),p50=np.median(wall),p95=np.percentile(wall,95),max=max(wall),slow=f"{h['i']}.{h['k']}.{h['seed']}")
            if phys:F.update(settled=mean(v['hp']for v in y),over_P=max(v['ms']/v['p_ms']for v in y))
            else:F.update(**{k:mean(v[k]for v in y)/(1e6 if k in ['policy','gen','encoding']else 1)for k in extra})
            rows.append(F)
    pairs='E58:S M50:S r:S P:S'if phys else 'G:D Glegacy:D M0:D Fd:D E58:D E58:S M50:S Ftree:S G:E58'
    p=[s.split(':')for s in pairs.split()]
    reported=paired4.analyze('native'if phys else 'math',OUT/f'lock/{label}.csv',OUT/f'score/{label}.csv',p)
    print(label,reported.get('absorption'))
    for a,b in p:
        s=reported[a+':'+b];q=s['paid_saved'];print(a,b,q['mean'],q['ci95'],s['status_pairs'])
        for seed in [0]+SEEDS:
            buf=defaultdict(list)
            for v,u in zip(byarm[a],byarm[b],strict=True):
                if seed and v['seed']!=seed:continue
                if 'dead'in (v['status'],u['status']):continue
                buf[v['i']].append(v['paid']-u['paid'])
            if not buf:continue
            worst=min(buf,key=lambda k:mean(buf[k]));best=max(buf,key=lambda k:mean(buf[k]))
            y=np.array([mean(buf[i])for i in sorted(buf)],dtype=np.float64)
            ix=np.random.default_rng(12402).integers(0,len(y),size=(10000,len(y)))
            lo,hi=np.quantile(y[ix].mean(1),[.025,.975])
            pp=[int(sum(y>0)),int(sum(y==0)),int(sum(y<0))]
            if seed==0:
                assert q['mean']==mean(y)and pp==q['positive_tie_negative']
                lo,hi=q['ci95'];trim=q['without_largest_absolute']
            else:trim=np.delete(y,np.argmax(abs(y))).mean()
            dist.append(dict(group=label,old=a,new=b,seed=seed or 'both',worlds=len(y),gain=mean(y) if y.any()else 0,lo=lo,hi=hi,positive=pp[0],tie=pp[1],negative=pp[2],
                trim=trim,best=best,best_gain=mean(buf[best]),worst=worst,worst_gain=mean(buf[worst]),worst_enc=worlds[worst]['enc']))
    save(f'score/{label}.json',reported)
    table(f'{label.upper()}.csv',rows);table(f'{label.upper()}-PAIRS.csv',dist)
    if grid:table(label.upper()+'-GRID.csv',grid)
if __name__=='__main__':
    for z in sys.argv[1:]:stats(z)
