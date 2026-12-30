"""Retrospective 2 x 2 split of the transfer destinations on the frozen tree.
Bit 1 updates a recipient's measured interval. Bit 2 updates its unobserved tail.
Every recipient keeps its original shallow input. Never extend the game tree."""
from sumss import *
from matrixss import r12
from backcheck import choose
from math import inf
def rerun(tree):
    # Millihitpoints here, converted at the root exactly as in the Rust trace.
    cached={}
    for i in reversed(range(len(tree))):
        arms=tree[i][-1]
        values=[[]for _ in range(4)]
        for spent,b,v,lo,hi,end,edges in arms:
            if not edges:
                for arr in values:arr.append(b)
                continue
            donors=[(bb,cached[t][0]) for _,_,_,bb,t,*_ in edges if t>=0 and cached[t][4]]
            totals=[spent*1000.]*4
            if donors:
                slope=[sum(cost[m]-.5*bb for bb,cost in donors)/len(donors)for m in range(4)]
            for w,p,c,bb,t,*_ in edges:
                assert t<0 or t>i
                assert -1e-10<=p<=w+1e-10
                g=w-p
                for mask in range(4):
                    x=0. if t<0 else cached[t][0][mask]-bb
                    y=max(-3000.,min(3000.,x))
                    if donors and t>=0:
                        _,low,high,opened,_=cached[t]
                        if not opened and low+1e-8<high:
                            delta=min(high,max(low,.5*bb+slope[mask]))-bb
                            if mask&1:x=delta
                            if mask&2:y=delta
                    totals[mask]+=p*(c+bb+x)+g*(c+bb+y)
            for m,x in enumerate(totals):
                assert lo-1e-4<=x and (hi is None or x<=hi+1e-4)
                values[m].append(x)
        indices=[choose(v)for v in values]
        best=[v[j]for v,j in zip(values,indices)]
        lower=min(a[3]for a in arms)
        upper=min(inf if a[4]is None else a[4] for a in arms)
        active=any(a[-1]for a in arms)
        complete=active and all(a[-2]or a[-1]for a in arms)
        cached[i]=(best,lower,upper,active,complete)
    return indices,[[int(x*1e6+.5)*1e-9 for x in v]for v in values]
def run():
    events=[]
    for idx,f in enumerate(sorted((OUT/'detail/hf').glob('*.gz'))):
        x=read(f);r=x['r'];v=ledger(x)
        table=get('matrix/hm/'+f.name)['table']
        assert menu(x)==table['menu']
        ids,cost=rerun(x['trace']['tree'])
        commit=[]
        for m,j in enumerate(ids):
            z=x['s']['menu'][j]
            post,cells=r12(table['stages'],j,cost[m],z[5]and z[6]>0)
            if m in (0,3):
                ref=v[2 if m==0 else 12]
                assert max(abs(p-q)for p,q in zip(cost[m],ref[3],strict=True))<2e-9
                assert ref[1:3]==[j,post],(r['key'],m,j,post,ref[1:3])
            commit.append(post)
        ref=get('price/hp/'+f.name)
        assert ref['domain']==2 and ref['count']==768 and menu(ref)==menu(x)
        score=price(ref);assert score is not None
        row=dict(key=r['key'],donor=r['donor'],cell=r['cell'])
        for m,label in enumerate(('baseline','physical','proxy','both')):
            j,t=ids[m],commit[m]
            delta=[p-q for p,q in zip(cost[m],cost[0])]
            gap=sum(abs(a-b)for i,a in enumerate(delta)for b in delta[:i])/max(1,len(delta)*(len(delta)-1)//2)
            row.update({label+'_pre':j,label+'_end':t,label+'_preU':score[j]-score[ids[0]],label+'_U':score[t]-score[commit[0]],
                label+'_spread':gap})
        events.append(row)
        if idx%100==99:info(idx+1)
    assert len(events)==519
    rows=[]
    for label in ('baseline','physical','proxy','both'):
        def t(q,col):return q[label+'_'+col]
        flow=[dict(donor=q['donor'],pre=t(q,'preU'),post=t(q,'U'),spread=t(q,'spread'))for q in events]
        rows.append(dict(trial=label,n=len(events),changedPre=sum(t(q,'pre')!=q['baseline_pre']for q in events),
            changedPost=sum(t(q,'end')!=q['baseline_end']for q in events),
            diffBoth=sum(t(q,'end')!=q['both_end']for q in events),
            sameChange=sum(t(q,'end')==q['both_end']!=q['baseline_end']for q in events),
            **interval(flow,'pre'),**interval(flow,'post'),**brief(flow,'spread')))
    output('DEST_DETAIL',[{k:fmt(v,6)if isinstance(v,float)else v for k,v in e.items()}for e in events])
    output('DEST',rows)
    for q in rows:print(q)
if __name__=='__main__':run()
