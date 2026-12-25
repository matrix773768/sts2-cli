"""Review audit builds against the external legacy binary using only cold receipts."""
from reader2 import *
def run():
    stats={};neg=[];counts={};samples={}
    for arm in ['anchors','vbase','hbase','hbase2']:
        p=K/arm;passes=load(p/'pass.json')
        for name,h in passes.items():
            if name=='manifest':continue
            f=p/name;assert digest(f)==h
            v=load(f);verify(v);equivalent(load(K/'legacy'/name),v)
            eq(load(K.parents[1]/'combat-kernel-1/run01/qualify'/name),v)
    cuts=load(K/'cuts.gz')
    for i in range(64):
        path=K/'anchors/full'/f'{i}.gz';a=load(path);verify(a)
        w=a['world'];c=w['search_log']
        for x,j in zip(cuts[2*i:2*i+2],[0,c[len(c)//2]['step']],strict=True):
            assert x['i']==i and x['n']==j and x['line']==w['tape'][:j]
            assert x['p']==digest(path)and sig(w['night'][j])==x['visible']
    for name in ('guard1','guard2','fresh','edges','corners','endings'):
        f=K/name;info=load(f/'pass.json');logs={};total=0
        for x in info:
            i=x['i'];a=x['a'];k=x['k'];c=cuts[i];path=f/'proof'/f'{i}-{a}-{k}.gz'
            assert digest(path)==x['proof']
            v=load(path);verify(v);q=v['world']['search_log'][0]
            old=load(K/'anchors/cuts'/f"{c['i']}-{c['n']}.gz")
            if k==24:eq(v,old)
            else:equivalent(v,old)
            z=q['nplan'];assert z['micro']['checks']==x['n']==q['stats']['steps']
            total+=x['n']
            if 'audit2'in z:
                h=z['audit2'];assert x['hist']==sig(h)==logs.setdefault(i,sig(h))
                assert len(h)==x['n']
                if k==1536 and a=='H':
                    # Negative control on an isolated transcript, never sent back to the simulator.
                    h[0][-1]['action']='invalid';assert sig(h)!=logs[i];neg.append([name,i])
                if name=='guard2'and i==0 and k==1152:
                    for prefix,action,reason in z['hv']['fallback']:
                        line=prefix+[action];tree={tuple(u[0]):u[-1]for u in h}
                        if len(prefix)>=2:
                            samples['injected']=[line,[tree[tuple(line[:j+1])]for j in range(len(line))]]
                            break
            if 'hv'in z:
                key=name+'/'+str(k);counts[key]=np.add(counts.get(key,[0]*16),z['hv']['counts']).tolist()
        stats[name]=dict(trials=len(info),all_edges=total,manifest=digest(f/'pass.json'))
    for u in load(K/'fixtures/pass.json'):
        for arm,h in u['receipt'].items():
            f=K/'fixtures'/f"{u['name']}-{arm}.gz";assert h==digest(f)
            v=load(f);verify(v);equivalent(load(K/'fixtures'/f"{u['name']}-RC.gz"),v)
    stress=np.sum([x['stress']for x in load(K/'corners/pass.json')if x['stress']],axis=0).tolist()
    assert stress[0] and stress[2] and stress[11] and len(neg)==20
    print(stats,stress,samples,flush=True)
    save(K/'mechanism.json',dict(reader=digest(Path(__file__)),stats=stats,counts=counts,negative=neg,stress=stress,samples=samples))
if __name__=='__main__':run()
