"""Offline DEV reader for a committed, legal menu. No identities in the wire."""
from crown import *
AUX='v31'
def review(h,r,s,acts,policy,salts,mask=3):
    arms=[(int.from_bytes(bytes(b),'little'),len(b))for b in acts]
    assert all(len(b) and len(b)<=16 for b in acts)
    v=send(h,'reeval',r,*policy.vec(),*s,len(arms),*sum(map(list,arms),[]),len(salts),mask,*salts)
    assert len(v['A'])==len(arms)
    assert all(a[0]==i and len(a)==394 for i,a in enumerate(v['A']))
    checks={(t,j,mode)for t in range(len(salts))for j in range(len(arms))for mode in range(2) if mask&(1<<mode)}
    if checks:
        assert len(v['Y'])==len(checks)and {tuple(q[:3])for q in v['Y']}==checks
    return v
def unit(tag=AUX):
    tested=[]
    with service(tag)as h,service(TAG)as ref:
        for r in rootset(['5777','30210','21450','163','4658','3714']):
            k=r['rank'];p=limb()
            a=quote2(h,r,p,161);before=quote2(ref,r,p,33)
            for j in ['U','F','L','M','V','J2']:assert a[j]==before[j],(k,j)
            c=decode(a);f=a['F'][c['j']]
            for t in a['B2']:
                m=dist2(a,t[0])
                assert t[2]>=t[3]
                for i,y in enumerate('turns attack heavy shuffle phase'.split()):
                    assert t[i+1]/1e12<=m[y]+1e-8
            v=review(h,r,r['state'],[code(o)for o in a['F']],p,[])
            assert [t[1]for t in v['A']]==[f[4]for f in a['F']]
            assert [t[2]*1000000 for t in v['A']]==[f[8]for f in a['F']]
            roots=[get(f'range2/{k}-{j}.gz')for j in range(3)]
            z=review(h,r,r['state'],[list(c['word'].to_bytes(c['length'],'little'))],p,[v['salt']for v in roots],6)
            for j,(_,_,_,paid,n,last)in enumerate(z['Y']):
                b=roots[j]['runs']['extra']
                assert (paid,n,last)==(b['paid'],len(b['steps']),b['last'])
            tested.append([k,a['B2'][c['j']],z['Y']])
            print(k,z['Y2'],[t[3] for t in z['Y']],flush=True)
    save(tag+'/readback.json',tested)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
