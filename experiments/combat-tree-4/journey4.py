"""Post-selection diagnostics only. Reopen recorded public observations, never execute another condition."""
from match4 import *
def observe(label):
    x=lock()
    rr=group(label)
    def fn(i,p):
        r=rr[i];seen={};refs=[];zz=[]
        with serve('v35p')as old:
            for k in range(4):
                rec=get(f'{label}/{4*i+k}.gz')
                g=rec['games']['E58']
                seq=ask(old,r,'trace',[rec['t'],*(a for pair in tape(g)for a in pair)])
                path=[]
                for t,s in zip(g['T'],seq['S'],strict=True):
                    u=tuple(s)
                    if u not in seen:
                        seen[u]=len(zz)
                        if t[5]>1:
                            z=cuts(p,r,[7,8,5,6],50,s)
                            top=z['h']
                            assert [top['path'],top['l'],top['c'],top['idx'],top['n'],top['z'][9]]==t[1:7]
                            if not t[0]:
                                before=get(f'{label}-pre/{i}.gz')['z']
                                assert z['normal'][:2]==before['normal']
                                assert [a[:27]for a in top['a']]==before['h']['a']
                        else:z=None
                        zz.append(z)
                    path.append(seen[u])
                refs.append(path)
        return dict(entry=r['entry'],refs=refs,zz=zz)
    lanes('journey/'+label,x['models'][:4],fn,len(rr),6)
    print(label,len(rr))
if __name__=='__main__':
    for lab in sys.argv[1:]:observe(lab)
