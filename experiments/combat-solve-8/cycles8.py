"""Check the first cycle of the frozen secondary price run. Work on public,
full-key decision states, preserving each physical transition and denominator.
The primary two-tier table never counts this separate experiment."""
from inter8 import *
from policyread8 import unpack,terminal
from policy8 import compact
from collections import Counter,deque
from fractions import Fraction as Q
MARK=101
def source():
    preflight()
    src=read(Z/'stops/primary.gz');v=src['rows'][MARK-1]
    doc=read(Z/f'policytrial/primary2/{MARK}.gz')
    assert doc['status']=='loop'and v['key']==doc['key'] and v['rank']=='17065'and v['j']==MARK
    return src['tag'],src['arm'],v
def encoded(s):return [str(s[0]),str(s[1]),str(s[2]),[[j,t]for j,t in enumerate(s[3:])if t]]
def policy(g,s,u,arm):
    if s[138]or s[243]or(s[79]==2 and not s[27]):
        assert u.menu(g,s)==[0];return [0]
    return quote(g,s,u,arm,0)[0]['path']
def travel(g,s,u,path):
    pay=0;assert path
    for j,a in enumerate(path):
        assert a in u.menu(g,s) and not (wire6.isdrink(s,a)or wire7.ppdrink(s,a))
        k,draw,end,den,rows=u.step(g,s,a)
        assert den>0 and sum(w for w,y in rows)==den and all(w>0 for w,y in rows)
        pay+=k
        if j+1<len(path):
            assert not end and not draw and len(rows)==1
            s=rows[0][1]
    return pay,den,rows
def build():
    tag,arm,v=source();g,root=subject(v)
    start=NS();keys={};nodes=[];graph={};opened={};stack=[];loop=None;atoms=0;exhausted=''
    def label(y):
        if terminal(y):return -1
        k=compact(y)
        if k not in keys:keys[k]=len(nodes);nodes.append(k)
        return keys[k]
    assert label(root)==0
    def enter(i,u):
        nonlocal atoms
        k=nodes[i];s=(*k[:3],*k[3])
        path=policy(g,s,u,arm)
        if not i:assert path==v['path']
        cost,d,ys=travel(g,s,u,path)
        atoms+=len(ys);mass=Counter()
        for w,y in ys:mass[label(y)]+=w
        graph[i]=[encoded(s),path,cost,d,list(map(list,mass.items()))]
        opened[i]=len(stack);stack.append([i,iter(mass)])
    with worker8(tag)as u:
        enter(0,u)
        while stack:
            i,choices=stack[-1]
            j=next(choices,None)
            if j is None:stack.pop();del opened[i];continue
            if j==-1:continue
            if j in opened and loop is None:
                loop=[opened[j],[t[0]for t in stack]+[j]]
                print('first loop',len(graph),loop[0],len(loop[1]),timestamp(),flush=True)
            if j in graph:continue
            if len(nodes)>=48000 or atoms>=500000 or NS()-start>=100*10**9:
                exhausted='bound';break
            enter(j,u)
            if len(graph)%5000==0:print(len(graph),len(nodes),atoms,round((NS()-start)/1e9,2),timestamp(),flush=True)
    assert loop
    if len(nodes)==len(graph):
        body=[graph[i]for i in range(len(nodes))]
        closed=True
    else:
        # Preserve all outcomes of the witness, but no large, partial graph.
        order=list(dict.fromkeys(loop[1]))
        tab={n:i for i,n in enumerate(order)}
        loop[1]=[tab[n]for n in loop[1]]
        body=[]
        for n in order:
            frame,path,cost,d,rows=graph[n]
            body.append([frame,path,cost,d,[[tab.get(k,-1 if k==-1 else -2),w]for k,w in rows]])
        closed=False
    doc=dict(tag=tag,arm=arm,rank=v['rank'],key=v['key'],loop=loop,closed=closed,atoms=atoms,graph=body,
             expanded=len(graph),seen=len(nodes),elapsed=NS()-start,limit=exhausted)
    save('policytrial/cycle40.gz',doc)
    print(len(graph),len(nodes),atoms,closed,round((NS()-start)/1e9,3),timestamp(),flush=True)
def components(table):
    size=len(table);seen=set();order=[];rev=[[]for _ in table]
    for i,(_,_,p) in enumerate(table):
        for j in p:
            if j>=0:rev[j].append(i)
    todo=[(0,False)]
    while todo:
        i,post=todo.pop()
        if post:order.append(i)
        elif i not in seen:
            seen.add(i);todo.append((i,True))
            todo.extend((j,False)for j in table[i][2]if j>=0)
    assert len(seen)==size
    blocks=[]
    for k in reversed(order):
        if k not in seen:continue
        group=[];todo=[k];seen.remove(k)
        while todo:
            j=todo.pop();group.append(j)
            for i in rev[j]:
                if i in seen:todo.append(i);seen.remove(i)
        blocks.append(group)
    assert not seen
    return blocks[::-1]
def price(table):
    # Sorted sinks first. Each transient block has a route to the terminal.
    blocks=components(table)
    out=dict(scc=len(blocks),largest=max(map(len,blocks)),cyclic=0,closed_classes=[],closed_traps=0)
    for block in blocks:
        group=set(block)
        if len(group)>1 or block[0]in table[block[0]][2]:out['cyclic']+=1
        if not any(k not in group for j in group for k in table[j][2]):
            out['closed_classes'].append(block)
            if all(table[j][0]>0 for j in group):out['closed_traps']+=1
    if out['closed_classes']:return dict(out,status='nonterminating')
    if out['largest']>48:return dict(out,status='large')
    values={-1:Q()}
    for block in blocks:
        pos={j:i for i,j in enumerate(block)};m=len(pos);mat=[]
        for i in block:
            c,d,rows=table[i];row=[Q(0)]*(m+1);row[pos[i]]=Q(d);row[-1]=Q(c*d)
            for j,w in rows.items():
                if j in pos:row[pos[j]]-=w
                else:row[-1]+=w*values[j]
            mat.append(row)
        for i in range(m):
            r=mat[i];pivot=r[i];assert pivot>0
            r[:]=[t/pivot for t in r]
            for j,t in enumerate(mat):
                if i==j or not t[i]:continue
                t[:]=[b-t[i]*a for a,b in zip(r,t)]
        for i,j in enumerate(block):values[j]=mat[i][-1]
    for i,(c,d,p)in enumerate(table):
        assert values[i]>=0 and (values[i]-c)*d==sum(w*values[j]for j,w in p.items())
    return dict(out,status='priced',ev=str(values[0]))
def verify_cycle():
    tag,arm,v=source();g,root=subject(v)
    doc=read(Z/'policytrial/cycle40.gz');assert (doc['tag'],doc['arm'],doc['key'])==(tag,arm,v['key'])
    states={compact(unpack(*r[0])):i for i,r in enumerate(doc['graph'])}
    assert states[compact(root)]==0 and len(states)==len(doc['graph'])
    table=[None]*len(states);start=NS()
    with worker8(tag)as u:
        for i in reversed(range(len(states))):
            rep,path,c,d,p=doc['graph'][i]
            s=unpack(*rep);assert policy(g,s,u,arm)==path
            paid,total,edges=travel(g,s,u,path)
            mass=Counter()
            for w,y in edges:mass[-1 if terminal(y)else states.get(compact(y),-2)]+=w
            assert paid==c and total==d and sum(mass.values())==d
            if doc['closed']:assert -2 not in mass
            target=Counter()
            for k,w in p:target[k]+=w
            assert target==mass
            table[i]=(c,d,mass)
    pivot,ids=doc['loop']
    assert ids[0]==0 and ids[-1]==ids[pivot]and len(set(ids[:-1]))==len(ids)-1
    prob=[Q(1),Q(1)];spent=[0,0]
    edges=[]
    for k,(i,j)in enumerate(zip(ids,ids[1:])):
        c,d,row=table[i];a=int(k>=pivot);n=row[j];assert 0<n<=d
        prob[a]*=Q(n,d);spent[a]+=c
        edges.append([i,j,c,n,d,len(row),doc['graph'][i][1]])
    result=dict(rank=v['rank'],closed=doc['closed'],trace=edges,pivot=pivot,prob=list(map(str,prob)),spent=spent,
                expanded=doc['expanded'],seen=doc['seen'],price_ns=doc['elapsed'],review_ns=NS()-start,
                witness=hashfile(Z/'policytrial/cycle40.gz'))
    if doc['closed']:result.update(price(table))
    else:result.update(status='partial')
    print({k:v for k,v in result.items()if k not in ('trace','witness','closed_classes')},timestamp(),flush=True)
    save('proof/cycle40.gz',result)
if __name__=='__main__':
    if sys.argv[1]=='build':build()
    else:verify_cycle()
