"""Acquire scalar endpoint differences. Feature discovery uses only a matrix of public response changes."""
from lab import *
import tabletop as bridge
from itertools import combinations
V=D/'multiple'
def both(keys):return [i+'+'*j for i in keys.split()for j in range(2)]
LEADS=both('Anger IronWave DefendIronclad Bash Thunderclap Tremble Uppercut Taunt Squash RageCard Pounce')
PROBES=both('StrikeIronclad DefendIronclad TwinStrike Impervious Dismantle Bully Dominate IronWave')
OLD=sorted(set(LEADS+PROBES+both('MoltenFist Dash Deflect')))
NEW=both('Break Assassinate BeamCell Fear Putrefy Shockwave KnowThyPlace StrikeSilent')
def catalogue():
    a,b=[bridge.call(k,'catalog',[])for k in (0,1)]
    assert a==b
    deck={}
    for r in a:
        if r['id'] not in OLD+NEW:continue
        for j,f in enumerate(r['forms']):
            name=r['id']+'+'*j
            assert r['on']and not f['unplayable']and f['cost']>=0
            deck[name]=[2*r['idx']+j,f['cost'],f['attack'],f['block']]
    assert set(deck)==set(OLD+NEW)
    return deck
def projection(row):return [row[i]for i in (3,4,5,2,6,7,1)]
def difference(a,b):
    return [a[0]-b[0],a[1]+a[2]-b[1]-b[2],b[3]-a[3],b[4]-a[4],b[5]-a[5],a[6]-b[6]]
def capture(tag,items,seed):
    cards=js(V/'face.json')
    commands=[bridge.cmd(seed+j,[cards[k]for k in keys],[8,80,76,2,s,d,0,0,0])for j,(keys,s,d)in enumerate(items)]
    records=bridge.dual('multiple/'+tag,commands,'tree')
    samples=[]
    for (keys,s,d),trace in zip(items,records,strict=True):
        row={u[0]:projection(u)for u in trace}
        path=[0,1,12,123][:len(keys)+1]
        assert all(k in row for k in path),(tag,keys,path)
        points=[row[k]for k in path]
        assert all(u[1]>0 for u in points)
        samples.append([keys,s,d,points])
    sig=put(V/(tag+'.gz'),samples)
    print(tag,len(items),sig)
    return samples
def basis(matrix,bases):
    # All distinguishable signatures must stay distinct after projection. Minimize columns then probes.
    vals=np.asarray(matrix)
    n=len(np.unique(vals,axis=0))
    columns=[j for j,v in enumerate(vals.T)if np.any(v)]
    best=None;result=None
    for size in range(1,6):
        for take in combinations(columns,size):
            parts=vals[:,take]
            if len(np.unique(parts,axis=0))!=n:continue
            nonzero=np.count_nonzero(parts,axis=1)
            span=np.max(np.abs(parts),axis=0)
            key=(len(set(j//6 for j in take)),int(nonzero.sum()),int(span.sum()),take)
            if best is None or key<best:
                best=key;result=parts
        if best is not None:break
    assert result is not None
    selected=best[-1]
    fields=[];z=[]
    for j,row in zip(selected,result.T):
        assert row.min()>=0 or row.max()<=0
        sign=1 if row.max()>0 else -1
        fields.append(dict(probe=PROBES[j//6],channel=j%6,base=bases[j],sign=sign))
        z.append(row*sign)
    return fields,np.array(z).T.tolist(),n
def discover():
    put(V/'face.json',catalogue())
    labels=['']+LEADS
    traces=capture('scan',[([i,t]if i else [t],0,0)for i in labels for t in PROBES],97451000)
    a=[]
    for keys,s,d,states in traces:
        assert states[-2][4:6]==[0,0]
        a.append(difference(*states[-2:]))
    raw0=np.array(a).reshape(len(labels),-1)
    b=(raw0-raw0[0])
    channels,values,n=basis(b,raw0[0].tolist())
    print(channels,n,len(set(v['probe'] for v in channels)))
    for u,v in zip(labels,values):print(u,v)
    matrix=save_np(V/'observations.npz',measured=raw0,changes=b)
    table('multiple-measures',[dict(name=i or 'empty',observations=len(PROBES),**{f'signal{k}':u for k,u in enumerate(row)})for i,row in zip(labels,values)])
    put(V/'coordinate.json',dict(matrix=matrix,labels=labels,fields=channels,values=values,signatures=n))
if __name__=='__main__':
    with job('multi-discover'):discover()
