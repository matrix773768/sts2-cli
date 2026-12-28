"""Read raw records directly. No score4, paired4, ledger or corrected-label routines."""
from env4 import *
import numpy as np
import random
from statistics import mean
def recalc(name):
    x=get('lock.json')
    phys=name=='native'
    labels=['P','E58','M50','S','r']if phys else ['E58','S','G','M50','M0','Fd','Ftree','D','Glegacy']
    keys=x['data'][name]
    t=get(f'score/{name}.json')
    assert not t['missing']and not t['unresolved']
    n=t['worlds'];k=len(keys)//n
    assert k==(1 if phys else 4)
    mat=np.empty((n,k,2,len(labels)),dtype=float)
    schedules=defaultdict(set)
    ordinal=sorted({str(w)for _,_,_,w,_ in keys})
    for j,(i,b,ticket,w,e)in enumerate(keys):
        u=get(f'{name}/{j}.gz')
        assert u['i']==i and u['world']==w and u['entry']==e
        assert ticket==u['key'if phys else 't'] and ticket not in schedules[w]
        schedules[w].add(ticket)
        for z,seed in enumerate(['51','173']):
            for l,a in enumerate(labels):
                v=u['games'][a if a in ('E58','G','Glegacy','P','r')else a+seed]
                if phys:
                    assert not v['death']
                    val=sum(max(0,x-y)for ss in v['events']for x,y in ss)
                    assert val==v['loss']
                else:
                    val=sum(a[3]for a in v['T'])
                    assert v['B'][0][:2]==[val,1]
                mat[ordinal.index(str(w)),b,z,l]=val
    assert len(schedules)==n and all(len(v)==k for v in schedules.values())
    g=random.Random(20261228)
    indices=np.fromiter((int(g.random()*n) for _ in range(n*10000)),int).reshape(10000,n)
    worlds=mat.mean(2).mean(1)
    checked=[]
    for pair,z in t.items():
        if ':'not in pair:continue
        a,b=map(labels.index,pair.split(':'));v=worlds[:,a]-worlds[:,b];r=z['paid_saved']
        assert r['mean']==v.mean() and r['positive_tie_negative']==[sum(v>0),sum(v==0),sum(v<0)]
        assert r['without_largest_absolute']==np.delete(v,abs(v).argmax()).mean()
        assert np.array_equal(np.sort(v[indices].mean(1))[[249,9749]],r['ci95'])
        checked.append(pair)
    return dict(stratum=name,worlds=n,conditions=k,n=len(keys)*2,checked=checked)
def roles():
    q=get('lock.json')
    rows={k:get('groups/'+k+'.gz')for k in get('design.json')['input']}
    bans={str(r['master'])for a in get(H/'roster.gz')['data'].values()for r in a}
    already=set(bans)
    for k,cases in rows.items():
        assert digest(OUT/f'groups/{k}.gz')==get('design.json')['input'][k]
        worlds={str(r['master'])for r in cases}
        assert not already&worlds;already.update(worlds)
    later={str(r['master'])for r in q['later']}
    assert not later&already
    old=set()
    reg=get(B/'native-registry.gz')['rows']
    source={str(w):str(master)for w,master,split in get(B/'origin.json')['worlds']if split==0}
    blocks={}
    for f,j,domain in get('replay.gz'):
        if f not in blocks:blocks[f]=get(B/(f+'.gz'))['meta']
        d,w,i,*_=blocks[f][j]
        assert d==domain and d in (0,1,2,3)
        who=str(reg[i]['master'])if d else source[str(w)]
        if d:assert reg[i]['seed']==w and reg[i]['role']=='fit'
        old.add(who)
    assert not old&(bans|later|{str(u['master'])for k in ['test','weak','dev','diag','native']for u in rows[k]})
    alt=get('before-training.json')['source']
    for f,h in alt.items():assert digest(HOME/f)==h
    return dict(legacy=len(old),banned=len(bans),later=len(later))
def example():
    import runner4 as rw
    first=get('pilotB/0.gz');row=get('groups/pilot.gz')[0]
    u=first['a']
    assert row['entry']==first['entry']
    i=u['H'][0][1];j=8;ticket=first['key']
    assert i==3
    if (OUT/'pilot-alt.gz').exists():assert u['A'][j][:23]==get('pilot-alt.gz')['act'][:23]
    with rw.serve('v1')as p,rw.serve('v35p')as old:
        results=[]
        for a in [u['A'][i],u['A'][j]]:
            v=rw.play(p,row,ticket,force=a[19:21])
            assert v['X'][0][2:4]==a[3:5]
            seq=[*a[19:21],*(k for z in v['T']for k in z[1:3])]
            z=rw.ask(old,row,'trace',[ticket,*seq])
            assert z['B'][0]==v['B'][0][1:3]and sum(c for c,_ in z['C'])==v['B'][0][0]
            results.append(v)
        assert results[0]['B']==u['B']and rw.tape(results[0])==rw.tape(u)[1:]
    file=OUT/'checks/pilot-twin.gz'
    if file.exists():
        rec=get(file)
        assert rec['k']==ticket
        for before,after in zip(rec['both'],results,strict=True):
            assert before['X']==after['X']and before['B']==after['B'] and rw.tape(before)==rw.tape(after)
    else:save(file,dict(k=ticket,i=i,j=j,both=results))
    return [v['B'][0][0]for v in results]
def main():
    pins()
    a=[recalc(n)for n in ('test','weak','native')]
    z=dict(score=a,pilot=example(),roles=roles(),lock=digest(OUT/'lock.json'))
    print(z);save('checks/cross.json',z)
if __name__=='__main__':main()
