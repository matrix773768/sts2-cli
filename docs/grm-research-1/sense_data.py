"""Build support with zero or a single active signature at the decision point."""
from sense_multi import *
def read_one(row,fields):
    ns,s,d,points=row
    diff=difference(*points[-2:])
    return [(j,(diff[f['channel']]-f['base'])*f['sign'])for j,f in enumerate(fields)if f['probe']==ns[-1]]
def anchors():
    state=js(V/'coordinate.json')
    witness={}
    for k,z in zip(state['labels'],state['values']):
        assert np.count_nonzero(z)<=1
        witness.setdefault(tuple(z),k)
    return state['fields'],witness
def acquire():
    fields,witness=anchors()
    probes=list(dict.fromkeys(f['probe']for f in fields))
    width=len(fields)
    # Only one command for each chosen probe, including the initial prefix endpoint.
    baseline=capture('identify',[([k,q],0,0)for k in OLD for q in probes],97452000)
    observed=defaultdict(dict)
    for r in baseline:observed[r[0][0]].update(read_one(r,fields))
    zero={k:[observed[k][j]for j in range(width)]for k in OLD}
    assert all(min(u)>=0 and np.count_nonzero(u)<=1 for u in zero.values())
    assert all(zero[k]==list(z)for z,k in witness.items()if k)
    query=[];keep=0
    for axis,k in witness.items():
        for m in OLD:
            before=[k]if k else []
            # Labels stop at the first action after each single activation.
            query.extend([(before+[m],s,d)for s,d in [(1,1),(4,3)]])
            if not k:continue
            j=next(i for i,v in enumerate(axis)if v)
            if any(v>0 for i,v in enumerate(zero[m])if i!=j):continue
            # Onset already known to stay within this axis on its own.
            query.append(([k,m,fields[j]['probe']],1,1))
            keep+=1
    assert len(set((tuple(ns),s,d)for ns,s,d in query))==len(query)
    series=capture('old',query,97454000)
    inputs={k:fh(V/k)for k in ['coordinate.json','scan.gz','face.json','observations.npz','identify.gz','old.gz']}
    print('zero',zero,'continued',keep)
    print(put(V/'data.json',dict(baseline=len(baseline),single=len(query)-keep,follow=keep,old=OLD,new=NEW,witness=[[k,z]for z,k in witness.items()],zero=zero,inputs=inputs)))
if __name__=='__main__':
    with job('multi-data'):acquire()
