"""Post-hoc descriptive guardrails for the initial comparison. No intervention claims."""
from base import *
from statistics_diag import intervals
def compute():
    out={}
    rows=readcsv(RES/'growth-units.csv')
    assignments=load(RES/'growth-allocation.gz')
    for name,condition in [
        ('take_take',lambda a,b,l:3 not in (a,b)),
        ('take_skip',lambda a,b,l:b==3),
        ('skip_take',lambda a,b,l:a==3),
        ('different_from_legacy',lambda a,b,l:a!=l),
        ('same_as_legacy',lambda a,b,l:a==l)]:
        points=[]
        for r,ref in zip(rows,assignments,strict=True):
            assert r['root']==ref['id']
            if condition(*ref['first']):
                points.append(dict(loss=float(r['D_mean']),win_pp=100*float(r['win_diff'])))
        out[name]=dict(n=len(points),estimates=intervals(points))
    return out
if __name__=='__main__':
    z=compute()
    p=RES/'contrast.json'
    if p.exists():assert load(p)==z
    else:put(p,z)
    print(z)
