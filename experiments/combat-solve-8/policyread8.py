"""Cold proof reader. Recreate the graph by physical branch support; reject
cycles and unreachable nodes. No saved lower solution selects an action."""
from inter8 import *
from collections import deque
def unpack(a,b,c,sparse):
    state=[0]*KEYS
    for i,n in sparse:
        assert 0<=i<KEYS and not state[i] and 0<n<256
        state[i]=n
    return int(a),int(b),int(c),*state
def terminal(s):
    assert not s[124]
    return not (s[3] or s[4] or s[5] or s[60] or s[236] or s[138] or s[89] or s[55] in (44,75))
def review(u,x,v,override=None):
    g,start=subject(v)
    pi={unpack(*row[:4]):row[-1]for row in x['pi']}
    assert len(pi)==x['calls']==len(x['pi']) and pi[start]==v['path']
    agenda=deque([start]);tree={};observed=Counter()
    while agenda:
        s=agenda.popleft()
        if s in tree:continue
        path=pi[s]
        assert path
        if override is not None and s==start:
            assert path==override
        elif x['arm']=='tail':
            word,size=map(int,u.call(g,'greedy',s,180,2))
            assert len(path)==size and int.from_bytes(path,'little')==word
            if s[138] or s[243] or (s[79]==2 and not s[27]):assert path==[0]
        elif s[138] or s[243] or (s[79]==2 and not s[27]):
            assert path==u.menu(g,s)==[0]
        else:
            # Reprice the deployed strategy, not just the saved witness.
            resp,_=quote(g,s,u,x['arm'],0)
            assert resp['path']==path
        z=s;direct=0
        for i,action in enumerate(path):
            assert action in u.menu(g,z)
            c,draw,end,n,edges=u.step(g,z,action)
            assert n==sum(w for w,y in edges)>0 and all(w>0 for w,y in edges)
            direct+=c
            if i+1<len(path):
                assert not end and not draw and len(edges)==1
                z=edges[0][1]
        observed.update(chance=int(len(edges)>1),atoms=len(edges))
        rows=Counter()
        for weight,y in edges:
            if terminal(y):continue
            assert y in pi
            rows[y]+=weight;agenda.append(y)
        tree[s]=(direct,end,n,rows)
    assert len(tree)==len(pi)
    for k in ['chance','atoms']:assert observed[k]==x[k]
    # Resolve only nodes whose nonterminal children are all closed.
    complete={}
    while tree:
        ready=[s for s,(_,_,_,children)in tree.items()if all(y in complete for y in children)]
        assert ready
        for s in ready:
            direct,turn,n,edges=tree.pop(s)
            costs=sum(complete[y][0]*w for y,w in edges.items())
            val=F(direct)+F(costs,n)
            worst=direct+max((complete[y][1]for y in edges),default=0)
            last=turn+max((complete[y][2]for y in edges),default=0)
            complete[s]=(val,worst,last)
    result=complete[start];assert result==(F(x['price']),x['worst'],x['horizon'])
    return result[0]
def run(source,out,bounds,*parts):
    preflight();q=read(Z/f'stops/{source}.gz');rows=q['stops']
    limits=defaultdict(F)
    for name in bounds.split(','):
        t=read(Z/f'bounds/{name}.gz')
        assert t['source']==source and t['tag']==q['tag']
        for v in t['data']:
            i=v['idx'];assert v['rank']==rows[i]['rank']
            limits[i]=max(limits[i],F(v['lower'],v['unit']))
    history=defaultdict(list);records={};reviewed={}
    for lane in parts:
        for p in (Z/f'policy/{lane}').glob('*.gz'):
            for x in read(p):
                i=x['idx'];v=rows[i]
                assert v['id']==x['id']and x['source']==source and x['at']==v['q']and x['tag']==q['tag']and x['arm']==q['policy']
                assert i not in records or records[i]['status']not in ('finite','complete')
                history[i].append([lane,x['status'],p.name]);records[i]=x
    assert sorted(records)==list(range(len(rows)))
    tally=Counter();outcomes=[];at=NS()
    with worker8(q['tag'])as u:
        for i,v in enumerate(rows):
            x=records[i];status=x['status']
            o=dict(i=i,rank=v['rank'],room=v['room'],old=v['old'],status=status,quote=v['q'],passes=history[i],
                   seconds=x.get('elapsed',0),calls=x.get('calls',0),chance=x.get('chance',0),atoms=x.get('atoms',0))
            if status=='complete':
                price=review(u,x,v);low=limits[i];assert low<=price
                gap=price-low
                o.update(price=str(price),lower=str(low),gap=str(gap),worst=x['worst'],terminal=x['horizon'])
                status='equal'if gap==0 else'within'if gap<=2 else'undecided'
            else:assert 'pi'not in x
            o['conclusion']=status;tally[status]+=1;outcomes.append(o)
            if i%128==127:print(i,tally,round((NS()-at)/1e9,1),timestamp(),flush=True)
    print(tally,round((NS()-at)/1e9,1),timestamp())
    save(f'proof/{out}.gz',dict(tag=q['tag'],arm=q['policy'],source=source,inputs=parts,bounds=bounds,results=outcomes))
if __name__=='__main__':run(*sys.argv[1:])
