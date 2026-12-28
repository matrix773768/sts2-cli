"""One common topology, then own scheduler. First action comparisons use the committed path."""
from screen4 import *
from fork4 import evaluate
def key(a):return tuple(a[19:21])
def head(p,r,m,b,alts=(),state=None):
    return roots(play(p,r,0,m,b,flags=9,alts=alts,state=state))[0]
def cuts(p,r,indices,b,state=None):
    h=head(p,r,0,58,indices,state)
    d=head(p,r,0,0,state=state)
    assert [a[:9]for a in d['a']]==[a[:9]for a in h['a'][:h['init']]]
    normal=[]
    for j,m in enumerate(indices):
        q=head(p,r,m,b,state=state);x=head(p,r,m,0,state=state)
        for a,c in zip(h['a'][:h['init']],x['a'],strict=True):assert a[:8]==c[:8]and a[23+2*j]==c[8]
        assert [a[:9]for a in x['a']]==[a[:9]for a in q['a'][:q['init']]]
        normal.append(dict(q=q,d=x))
    return dict(h=h,d=d,normal=normal)
def models4(best):
    return SEEDS+['a'+a+str(s)for a in dict.fromkeys([best,'F','Q','T','J','K'])for s in SEEDS]
def diag(label,n):
    sel=get('selection.json');best=sel['selected'];b=sel['b']
    models=models4(best)
    rows=group('diag')
    plan=[]
    with serve('v1',models)as p:
        for j,r in enumerate(rows):
            z=cuts(p,r,list(range(5,5+len(models))),b)
            h=z['h']
            actions={key(a):a for a in h['a']}
            for q in z['normal']:
                for a in q['q']['a']:
                    if key(a)not in actions:
                        c=a[:];c[0]=len(h['a']);c[8:10]=[None,None]
                        h['a'].append(c);actions[key(c)]=c
            plan.append(dict(row=j,source=h,arms={str(a[0]):a[0]for a in h['a']}))
            save(f'{label}/sheet{j}.gz',dict(models=models,z=z))
    print('repricing',sum(len(z['arms'])for z in plan),len(models))
    evaluate(label,rows,plan,'v1',5,int(n))
if __name__=='__main__':diag(*sys.argv[1:])
