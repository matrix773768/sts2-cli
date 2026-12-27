"""Recover the actual decisions behind the extreme paired entries, without a solver run."""
from timed8 import locked as selection8
from story8 import story as original_story8
from match8 import *
def replay(label):
    bind8()
    tag,a,rows,ordered=selection8(label)
    data=read(Z/f'study/valid-{label}.gz')
    want={}
    def mark(r,k):want.setdefault(r['j'],[]).append(k)
    ok=[r for r in data['items']if r['common']]
    for base in ('PW'if label=='transfer'else'P'):
        for room in ('Normal','Weak'):
            pool=[r for r in ok if r['room']==room]
            if not pool:continue
            def dif(r):return r[base]['loss']-r[a]['loss']
            mark(max(pool,key=dif),room+' gain '+base);mark(min(pool,key=dif),room+' regression '+base)
            for k,y in [('lost',a),('rescued',base)]:
                case=next((r for r in pool if r[y]['dead']and r[a]['dead']!=r[base]['dead']),None)
                if case:mark(case,room+' '+k+' '+base)
    if ok:mark(max(ok,key=lambda x:x['ratio']),'peak')
    uncovered=set()
    for j,stage,walk,n,hits,mass,den,w,k in data['obs']:
        if hits==0 and j not in uncovered:
            mark(data['items'][j-1],'missed by both sets')
            uncovered.add(j)
        if len(uncovered)>=2:break
    examples=[];p=Probe('g3')
    try:
        entries=actual([ordered[i]for i in want])
        for j,why in sorted(want.items()):
            r=ordered[j];x=entries[r['entry']]
            z=read(Z/f'paired/{label}/{j}.gz')
            arms=a+('PW'if label=='transfer'else'P')
            y=original_story8(p,x,r,z['results'],arms)
            y.update(j=j,labels=why,area=rows[j]['area'])
            y['stages']=[]
            at=0
            for q in z['results'][a]['quotes']:
                b=q['choices'][q['best']]
                y['stages'].append(dict(index=at,path=q['path'],roots=q['roots'],trials=q['trials'],mean=b['total']/b['n'] if b['n'] else None,
                                        hits=q['hits'],changed=q.get('replay',{}).get('changed'),inner=q.get('inner')))
                at+=len(q['path'])
            assert at==len(z['results'][a]['tape'])
            print(j,y['rank'],why,[(b,s['loss'])for b,s in y['summary'].items()],flush=True)
            examples.append(y)
    finally:p.close()
    save(f'study/examples-{label}.gz',examples)
if __name__=='__main__':replay(*sys.argv[1:])
