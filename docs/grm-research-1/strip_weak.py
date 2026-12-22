"""No teacher codes in the weak development release. Same public attributes under a fixed relabeling."""
from lab import *
def go():
    visible=js("visible.json")
    r=np.random.default_rng(729017)
    # Drop flags and macro names. IDs in a field share a permutation.
    props=r.permutation(12)
    rawfields=r.permutation(21)
    remap=[r.permutation(k)for k in [6,4,2,4]]
    def transform(q,w,y):
        m=[int(props[t]) if t>=0 else -1 for t in q[:3]]+[int(a[v])for v,a in zip(q[3:],remap)]
        s,e,t,l,rows=w
        x=np.array([list(u)+[s,e,t]for u in rows],np.int32)[:,rawfields]
        return [m,[l,x.tolist()],y]
    data={}
    for tag in ['training','development']:
        f=D/f'visible/{tag}.gz'
        assert fh(f)==visible['files'][tag]
        z=unpack(f)
        if tag=='training':
            u=[[j,*transform(q,w,y)]for j,q,w,y,_ in z]
        else:
            u=[[key,*transform(*v)]for key,rows in sorted(z['panel'].items())for v in rows]
        data[tag]=put(D/f'weak/{tag}.gz',u)
    roles={'cost':16,'energy':19,'threshold':20}
    position={k:rawfields.tolist().index(a)for k,a in roles.items()}
    # Preserve role information for the typed constraint grammar only.
    h=put(D/'weak/evidence-map.json',dict(column=rawfields.tolist(),property=props.tolist(),control=[t.tolist()for t in remap]))
    print(put('weak-input.json',dict(code=fh('strip_weak.py'),data=data,roles=position,map_digest=h)))
if __name__=='__main__':
    with job('weak-strip'):go()
