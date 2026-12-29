"""Final development dress rehearsal after combining independently tested ideas."""
from proposals8 import *
from wide8 import selection
from config8 import compare_cfg
def assemble(tag,name,trial,sand,n):
    assert not (OUT/'freeze.json').exists()
    s=get(f'study/{trial}/study.json')
    assert s['access']=='DEV'
    b=s['arms']
    a={k:dict(b[k],sand=sand)for k in ('U','E','R','D')}
    compare_cfg(dict(U=a['U'],K=a['E'],R=a['R'],D=a['D']))
    # T uses E58 in its own domain. K is separately measured in the entire native domain.
    a.update(T=dict(a['U'],math=True),P=None)
    grid=cohort('dev',192)
    rows=[]
    for c in CELLS:
        used=set()
        for j,(i,u)in sorted(enumerate(grid[c]),key=lambda x:sha(raw(['dress-v1',x[0],c]))):
            if i in used:continue
            used.add(i);rows.append([c,j,i,u])
            if len(used)==n:break
    test(name,tag,n,a,subset=sorted(rows,key=lambda z:sha(raw(['dress-v1',z]))))
if __name__=='__main__':assemble(*sys.argv[1:4],*map(int,sys.argv[4:]))
