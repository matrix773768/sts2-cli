"""Per-cell public decisions and chance edges. Labels are research-only."""
from tighten import *
def pack(i,a):
    dest=OUT/f'public/{cell(i,a)}.gz'
    if dest.exists():return
    proof=read(file(i,a));nodes={};actions={};sources=[];deals={};ignored=0
    def number(k):
        return nodes.setdefault(k,len(nodes))
    def action(st,act,c):
        key=(st,act)
        if key in actions:return actions[key][0]
        g,b,h,e,d=st
        cost,edges,den=split(a,st,act);assert cost==c
        nxt=[]
        for child,w in edges:
            y,r,hh,u,m=child
            if hh is not None:nxt.append([number(child),w]);continue
            if child not in deals:
                ds,n=draws(a,y[-1],r)
                deals[child]=(len(deals),n,[(number((y,x,h2,3,0)),weight)for h2,x,weight in ds])
            nxt.append([-1-deals[child][0],w])
        assert not edges or sum(w for j,w in nxt)==den
        idx=len(actions);actions[key]=(idx,number(st),act,c,den,nxt)
        return idx
    values={};root_ids=[]
    for g in roots(i):
        ds,n=draws(a,0,deck(a))
        root_ids.extend([rid(g),number((g,r,h,3,0)),w,n*len(roots(i))]for h,r,w in ds)
    for t,g,b,h,e,d,k,c,v in proof['graph']:
        st=tuple(g),tuple(b),tuple(h),e,d
        j=number(st);assert values.setdefault(j,v)==v
        sources.append([action(st,tuple(k),c),t])
    assert len(values)==len(nodes)
    optimal=len(nodes)
    obs=[];tail={}
    for row in read(bestfile(i,a)):
        actual=[]
        for p in row['log']:
            g,h,b,e,d=p['start'];st=tuple(g),tuple(b),tuple(h),e,d;j=number(st)
            if j in values:assert F(p['value'])<=F(values[j])<=hi(p['upper'])
            idx=action(st,tuple(p['act']),p['paid'])
            label=(idx,p['value'],p['upper'],*p['Q'])
            actual.append((j,tail.setdefault(label,len(tail)),p['turn'],p['off']))
        obs.append([row['master'],row['arm'],actual])
    val=dict(i=i,a=a,cards=DECKS[a],proof=hashfile(file(i,a)),gap=hashfile(bestfile(i,a)),roots=root_ids,states=list(nodes),optimal=values,choice=sources,deals=list(deals.values()),edges=list(actions.values()),labels=list(tail),visited=obs)
    put(dest,val)
    print(cell(i,a),optimal,len(nodes),len(actions),len(tail),now(),flush=True)
if __name__=='__main__':
    gc.disable()
    for i,a in cases(True):
        if file(i,a).exists()and bestfile(i,a).is_file()and ((i,a)not in [(4,22),(7,4)] or len(sys.argv)>1):
            pack(i,a)
            gc.collect()
