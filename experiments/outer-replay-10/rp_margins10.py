"""Post-read diagnostic only. No new labels, optimization settings or model fit.
Does choosing each card by its average across all 16 partners reproduce X's gain?
"""
from rp_report10 import *

def marginal(scores):
    # Each of the three lists contains four equally weighted marginal means.
    # Summing integer losses over 16 partners at fixed K preserves exact ties.
    margins=[[fmean(scores[p] for p in LEAVES if p[j]==i) for i in range(4)] for j in range(3)]
    winners=[[i for i,x in enumerate(m) if x==min(m)] for m in margins]
    best=list(product(*winners))
    assert best==[p for p in LEAVES if all(margins[j][i]==min(margins[j]) for j,i in enumerate(p))]
    return margins,best

def extra_tables():
    data=setup('held')
    ctx=list(context(data,observe('A'),observe('B')))
    lookup={(d['id'],d['enemy'],d['discovery'],d['k']):d['paths'] for g in ('A','B') for d in decided(g)['picks']}
    raw=[];examples=[];changed=[]
    for meta,hist,models,a,b in ctx:
        u=meta['id']
        bypath={tuple(n['path']):n for n in data['lock']['prediction']['trees'][u][:84]}
        for model in models:
            p,policy=registered(model)
            g,x=(tuple(policy[t]['path']) for t in ('D1','D3'))
            if g==x:continue
            selected=[values(z)[g]-values(z)[x] for z in (a,b)]
            changed.append(dict(**meta,run=model['run'],arm=model['arm'],D1=g,D3=x,gap=p[g]-p[x],
                same_state=int(bypath[g]['state']==bypath[x]['state']),same_public=int(bypath[g]['N']==bypath[x]['N']),
                A=selected[0],B=selected[1],delta=fmean(selected)))
        for test,disc,src,hold in [('A','B',b,a),('B','A',a,b)]:
            y=values(hold)
            risk=values(hold,target=1)
            for k in rounds(disc):
                s=values(src,k)
                margins,top=marginal(s)
                m=top[0]
                c=lookup[u,meta['enemy'],disc,k]
                assert c==direct(s)
                x,g=(tuple(c[v]['path']) for v in ('X','G'))
                first_dead=all(all(d for _,d in src[p][:k]) for p in seq(1))
                leaf_dead=all(all(d for _,d in src[p][:k]) for p in LEAVES)
                raw.append(dict(**meta,k=k,discovery=disc,test=test,margins=margins,M=m,X=x,G=g,
                    ties=len(top),first_dead=int(first_dead),leaf_dead=int(leaf_dead),
                    hp=y[m],death=risk[m],M_vs_G=y[g]-y[m],X_vs_M=y[m]-y[x],X_vs_G=y[g]-y[x],
                    M_vs_history=y[hist]-y[m],same=int(m==x),shared_X_vs_M=fmean(y[p] for p in top)-average(inner(c['X']),y)))
                if k==8:
                    for name,path in [('X',x),('G',g),('M',m),('history',hist)]:
                        examples.append(dict(**meta,discovery=disc,test=test,method=name,path=path,discovery_hp=s[path],
                            validation_hp=y[path],death=risk[path],losses=[v for v,_ in hold[path]],
                            deaths=[d for _,d in hold[path]]))
    summary=[]
    for (k,),r in groups(raw,['k']).items():
        for test,v in foldsets(r):
            for block,q in scope(v):
                for f in ('M_vs_G','X_vs_M','M_vs_history','X_vs_G','shared_X_vs_M'):
                    summary.append(dict(k=k,test=test,scope=block,metric=f,**summarize(q,f),
                        **{z:wa(q,z) for z in ('hp','death','same','first_dead','leaf_dead')}))
    return dict(margins=raw,margin_summary=summary,measured_paths=examples,model_changes=changed)

if __name__=='__main__':
    gate(50000000,False)
    gc.disable()
    d=extra_tables()
    publish(d)
    print({k:len(v) for k,v in d.items()})
