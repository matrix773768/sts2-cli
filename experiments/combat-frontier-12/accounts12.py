"""Sum native events between cuts directly. No teacher label maker used here."""
from measures12 import *
from law12 import valid
def load(name):
    d=W/f'inputs/value_{name}'
    return read(d/'keys.gz'),{p.stem:np.load(p,mmap_mode='r')for p in d.glob('*.npy')}
def variance():
    tr,raw=load('train');dv,dev=load('dev');samples=defaultdict(list);vars_=defaultdict(list)
    def stress(d,i):return int(d['z'][i,10]*30>=10)+int(d['z'][i,10]*30>=22)
    for i,z in enumerate(tr):
        if z[1]=='V' and z[6]==0:samples[z[7],stress(raw,i)].append(float(raw['y'][i])*80)
    for (k,s),ys in samples.items():
        if len(ys)>1:vars_[s].append(float(np.var(ys,ddof=1)))
    global_=np.mean([v for group in vars_.values() for v in group]);assert global_>0
    lookup={x[7]:i for i,x in enumerate(dv)if x[1]=='N'}
    est=read(W/'review/outputs/KB_120_full.gz')['var']
    v=read(W/'variance.gz');lines=[]
    for k,a in v['groups'].items():
        if len(a)<8:continue
        assert len({t[0]for t in a})==len(a)
        i=lookup[k];s=stress(dev,i);y=np.array([t[1]for t in a])
        lines.append(dict(board=k,donor=dv[i][2],n=len(a),bar=float(y.mean()),v=float(y.var(ddof=1)),pressure=s,
                     base=global_,grouped=float(np.mean(vars_[s]))if s in vars_ else global_,network=est[i][0]*6400))
    assert len(lines)>=32 and sum(x['n']>=32 for x in lines)>=8
    scores={};observed=np.array([x['v']for x in lines]);who=[x['donor']for x in lines]
    for col in ('base','grouped','network'):
        pred=np.array([x[col]for x in lines])
        scores[col]=dict(mae=interval(abs(pred-observed),who),mse=interval((pred-observed)**2,who),
                bins=[[len(sel),float(np.mean(pred[sel])),float(np.mean(observed[sel]))]for sel in np.array_split(np.argsort(pred),4)])
    print('variance',len(lines),{k:len(v)for k,v in vars_.items()},[(k,t['mae'])for k,t in scores.items()])
    save(W/'review/variance.json',dict(groups=lines,trains={k:stats(v) for k,v in vars_.items()},scores=scores))
def ledger():
    from native12 import Probe
    names,d=load('dev')
    addr={(r[0],r[6]):(i,r[7])for i,r in enumerate(names)if r[1]=='N'}
    checks=[];types=Counter();scale=[25,15,80,1,12,25,8,10,4,3,1,60,5]
    with closing(Probe()) as pr:
        for p in sorted((W/'natural/dev').glob('*')):
            v=read(p);k=v['id'];tape=v['tape']
            native=pr(k,tape,trace=True)
            assert native==v['full']
            trail=native['trail'];end=native['end'];events=[];cuts=[];tags=[]
            for y in trail:
                for b,e in y['cuts']:
                    events.extend(e);cuts.append((b,len(events),y['i']))
                events.extend(y['events'])
            for i,(b,at,move)in enumerate(cuts):
                ix,adr=addr[k,i];assert sig(b)==adr
                assert abs(float(d['y'][ix])*80-end)<.00002
                for j,span in enumerate([1,2,4]):
                    c,stop,after=cuts[i+span]if i+span<len(cuts)else (None,len(events),len(tape))
                    block=events[at:stop]
                    hp=[t for t in block if t[0]=='rep9d_hp']
                    cost=sum(max(0,x[1]-x[2])for x in hp)
                    selfpay=sum(max(0,x[1]-x[2])for x in hp if x[3].startswith('card:'))
                    incoming=sum(max(0,x[1]-x[2])for x in hp if x[3].startswith('intent:'))
                    healing=sum(max(0,x[2]-x[1])for x in hp)
                    stage=d['stage'][ix,j]*scale
                    h=c['hp']if c else end
                    truth=[cost,h-b['hp']+cost,h,int(c is not None),selfpay,incoming]
                    assert np.max(abs(stage[:6]-truth))<2e-5,(k,i,stage,truth)
                    assert abs(stage[11]-end+h)<.0001
                    if not c:
                        assert not d['zm'][ix,j,6] and not d['zm'][ix,j,9]
                        if j:assert stage[0]+1e-5>=d['stage'][ix,j-1,0]*25
                    else:
                        ps=dict(c['powers'])
                        assert np.max(abs(stage[[6,7,8,9,12]]-[ps.get('Strength',0),ps.get('Vigor',0),c['energy'],len(c['potions']),ps.get('DemonForm',0)]))<1.e-5
                    destinations=c['enemies']if c else []
                    targets=[]
                    for t,e in enumerate(b['enemies']):
                        if not valid(e):continue
                        assert t<6
                        kind=e['kind'];other=destinations[t]if len(destinations)>t else None
                        bound=bool(valid(other)and other['kind']==kind)
                        raw=sum(max(0,u[6])for u in block if u[0]=='player' and u[4]=='enemy:'+kind.split('"')[1])
                        expected=[max(0,e['hp']-other['hp'])if bound else e['hp'],raw,int(bound)]
                        assert np.max(abs(d['target'][ix,j,t]*[100,30,1]-expected))<2e-5
                        targets.append([t,kind,bound,expected,d['tm'][ix,j,t].tolist()])
                    new=[[n,e['kind']]for n,e in enumerate(destinations)if valid(e)and
                        (n>=len(b['enemies']) or not valid(b['enemies'][n])or b['enemies'][n]['kind']!=e['kind'])]
                    types.update(windows=1,heal=truth[1]>0,active=selfpay>0,absorption=c is None,
                        victory=not c and end>0,loss=not c and end==0,rebinding=bool(new),unknown=cost!=selfpay+incoming,
                        nonledger=truth[1]!=healing)
                    checks.append([k,i,span,move,after,truth,healing,targets,new,sig(block)])
    scores={}
    for arm in ['KB','noZ','K0','KA']:
        v=read(W/f'review/outputs/{arm}_120_full.gz')
        keep=[i for i,r in enumerate(names) if r[1]!='T']
        def metric(pred,ref,w,scale,axes):
            err=abs(np.array(v[pred])[keep]-d[ref][keep])*scale
            count=d[w][keep].sum(axes)
            return [count, (err*d[w][keep]).sum(axes)/np.maximum(1,count)]
        scores[arm]=dict(stage=metric('z','stage','zm',scale,0),target=metric('target','target','tm',[100,30,1],(0,2)))
    print(types,flush=True)
    print(scores['KB']['stage'][1].round(3))
    save(W/'review/ledger.gz',dict(checked=checks,counts=types,scores=scores))
if __name__=='__main__':variance();ledger()
