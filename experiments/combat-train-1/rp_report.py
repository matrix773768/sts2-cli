"""Rebuild every frozen label through full-chain depth slices and evaluate dev strata."""
from session import *
from dataset import Dataset
def digest(a):return hashlib.sha256(a.tobytes()).hexdigest()
def main():
    guard(late=True)
    v=Dataset(verify=True);lock=read(LOCK);verify_code(lock['code'])
    with np.load(open_pin(lock['sequence'])) as data:seq={k:data[k] for k in data.files}
    with np.load(open_pin(read(open_pin(lock['prep']))['map'])) as f:
        ids,local=f['ids'],f['local']
    n=246377;train=v.points[ids[:n]];dev=v.points[ids[n:]];h=train['h'];y=train['y']
    bf=v.fights[train['battle']];first=ids[:n]-bf['off'];last=bf['n']-first-1
    assert np.array_equal(last==0,train['next']==-1)
    fwd=[np.flatnonzero(first==j) for j in range(1,first.max()+1)]
    rev=[np.flatnonzero(last==j) for j in range(1,last.max()+1)]
    chains=defaultdict(list);ledger=[]
    for ref in read(R/'trained.json')['all']:
        a=read(open_pin(ref));chains[a['name']].append(a)
    assert set(chains)==set(NAMES)
    devpred={};cost=[];devrows=[]
    for name in NAMES:
        guard(late=True)
        rows=chains[name];seed,arm=name.split('-',1);valid=[]
        for z in rows:
            start,j=z['start'],z['stop'];g=seq[seed][start:j];d=local[g]
            assert digest(g)==z['draw'] and digest(seq['lr'][start:j])==z['learning']
            with np.load(open_pin(z['evidence'])) as f:
                assert f['stats'].shape==(256,2) and np.isfinite(f['stats']).all()
                if name.endswith('MC'):loss=h[d]-y[d]
                else:
                    active=np.zeros(n,bool);active[d]=True
                    for i in fwd:active[i]|=active[i-1]
                    idx=np.flatnonzero(active&(last>0))+1
                    assert z['successor']==digest(idx) and len(idx)==z['n']
                    w=np.zeros(n);w[idx]=f['frozen']
                    value=y.astype(float)
                    for i in rev:value[i]=(1-.7)*w[i+1]+.7*value[i+1]
                    loss=h[d]-value[d]
                assert digest(loss.astype('f4'))==z['target']
                if z['dev'] is not None:
                    a=f['dev'];err=(a-dev['y'])**2
                    by=v.fights[dev['battle']]['group']
                    score=np.sqrt(np.mean([err[by==v.number('group',r)].mean() for r in TIERS]))
                    valid.append((score,j,a))
            ledger.append({k:z[k] for k in ('name','stop','n','loss','clip','spread','refresh','training','evaluation','write','wall','peak')})
        best=min(valid,key=lambda a:a[:2]);choice=read(R/'cold.json')['selection'][name]
        assert choice['step']==best[1] and abs(choice['score']-best[0])<1e-10
        for stage,z in [('selected',best),('last',valid[-1])]:devpred[name,stage]=z[2]
        costs={k:sum(z[k] for z in rows) for k in ('refresh','training','evaluation','write','wall','clip','n')}
        cost.append(dict(name=name,updates=j,draws=j*160,steps_s=j/costs['wall'],max_alloc=max(z['peak'] for z in rows),**costs))
        print(name,len(rows),'targets',round(best[0],5),flush=True)
    # P0 development predictions were cold-verified in the original DATA1 proof.
    prior=read(PREV/'results/fresh-dev.json')
    with np.load(open_pin(prior['predictions'])) as f:
        ix=np.argsort(f['ids']);assert np.array_equal(f['ids'][ix],np.sort(ids[n:]))
        devpred['P0','base']=f['yhat'][ix[np.searchsorted(f['ids'][ix],ids[n:])],0].astype(float)
    meta=v.fights[dev['battle']]
    left=meta['off']+meta['n']-ids[n:];assert np.all(left>0)
    for g in TIERS:
        mask=meta['group']==v.number('group',g)
        cats=[('tier',g,mask)]
        for en in np.unique(meta['enc'][mask]):cats.append(('enemy',v.label('enc',en),mask&(meta['enc']==en)))
        for tag,a,b in [('1',1,1),('2-3',2,3),('4-6',4,6),('7+',7,10000)]:
            cats.append(('remaining',tag,mask&(left>=a)&(left<=b)))
        for dim,label,which in cats:
            target=dev['y'][which];death=target==0
            assert len(target)>0
            for (name,stage),yp in devpred.items():
                yp=yp[which];e=yp-target
                devrows.append(dict(name=name,stage=stage,room=g,type=dim,label=label,C=len(e),death=death.sum(),
                     mean_Y=target.mean(),rmse=np.mean(e**2)**.5,bias=e.mean(),death_pred=yp[death].mean() if death.any() else ''))
    table('dev.csv',devrows);table('cost.csv',cost);table('blocks.csv',ledger)
    emit('targets.json',dict(blocks=len(ledger),labels=sum(q['draws'] for q in cost),td_forward=sum(q['n'] for q in cost),
                            source=pin(R/'trained.json'),baseline=prior['predictions']))
if __name__=='__main__':main()
