"""NumPy CPU reference for a public map. No game, file or scheduler access.
For every node u, graph[u] = (children, actions). An action is (indices, masses).
Arrays have shape (number of live states, number of outcomes). A missing mass
represents death. Use terminal[s] only after a completed Boss transition.
Shapes can be shared by node type. Build and validate once, never from hidden RNG.
"""
import numpy as np

def kernel(indices, masses):
    i = np.asarray(indices)
    p = np.asarray(masses, dtype=np.float64)
    if (i.dtype.kind not in 'iu' or i.shape != p.shape or i.ndim != 2
        or not i.size or np.any(i<0) or np.any(i>=len(i))
        or not np.isfinite(p).all() or np.any(p<0) or np.any(p.sum(1)>1+1e-10)):
        raise ValueError('invalid live-state kernel')
    return i.astype(np.intp,copy=False),p

def solve(graph,roots,terminal,beta=1.0):
    """Backward induction. Input actions are validated by kernel() at construction.
    Returns root values and per-action values at each reachable node.
    beta=1 means nominal risk. beta>1 penalizes mortality via survival**beta.
    """
    terminal=np.asarray(terminal,dtype=float)
    if (terminal.ndim!=1 or not terminal.size or not np.isfinite(terminal).all()
            or np.any(terminal<0) or not np.isfinite(beta) or beta<=0):
        raise ValueError('invalid terminal utility or risk')
    visiting=set()
    values={}
    actions={}
    def value(u):
        if u in visiting: raise ValueError('map cycle')
        if u in values: return values[u]
        visiting.add(u)
        children,opts=graph[u]
        if not opts: raise ValueError('no action')
        # After the current outcome is observed, choose the best available edge.
        future=np.maximum.reduce([value(v) for v in children]) if children else terminal
        q=[]
        for i,p in opts:
            if len(i)!=len(terminal): raise ValueError('state size')
            z=(p*future[i]).sum(axis=1)
            if beta!=1:
                m=p.sum(1)
                z *= np.where(m>0,m,1.)**(beta-1)
            q.append(z)
        actions[u]=np.stack(q)
        values[u]=actions[u].max(axis=0)
        visiting.remove(u)
        return values[u]
    return np.stack([value(u) for u in roots]),actions

def frontier(nodes,roots):
    """nodes[id]=(public room name, children). Return nondominated (elite,camp) pairs."""
    seen=set()
    memo={}
    def visit(u):
        if u in seen: raise ValueError('map cycle')
        if u in memo: return memo[u]
        seen.add(u)
        room,children=nodes[u]
        tails=set().union(*(visit(v) for v in children)) if children else {(0,0)}
        best=-1
        out=[]
        for e,c in sorted(tails,reverse=True):
            if c>best:
                out.append((e+int(room=='Elite'),c+int(room=='RestSite')))
                best=c
        memo[u]=tuple(out)
        seen.remove(u)
        return memo[u]
    return {u:visit(u) for u in roots}

def test():
    # Two live states. A risky action with higher upside works only at high HP.
    mixed=kernel([[0,1],[0,1]],[[.5,.5],[.5,.5]])
    risky=kernel([[1],[1]],[[.1],[1.]])
    safe=kernel([[0],[0]],[[1.],[1.]])
    graph={'fork':(('elite','safe'),[mixed]),'elite':((),[risky]),'safe':((),[safe])}
    v,q=solve(graph,['fork'],[.6,1.])
    np.testing.assert_allclose(v,.8) # committed in advance: max(.55,.6)=.6
    v,_=solve({'camp':((),[safe,risky])},['camp'],[.6,1.])
    np.testing.assert_allclose(v,[[.6,1.]])
    v,_=solve(graph,['elite'],[.6,1.],2.)
    np.testing.assert_allclose(v,[[.01,1.]])
    dead=kernel([[0],[0]],[[0.],[0.]])
    v,_=solve({'boss':((),[dead])},['boss'],[1.,1.],.8)
    np.testing.assert_equal(v,0.)
    assert frontier({0:('Monster',[1,2,3]),1:('Elite',[]),2:('RestSite',[]),
                     3:('Unknown',[])},[0])[0]==((1,0),(0,1))
    for bad in (lambda:kernel([[0]],[[1.1]]),lambda:kernel([[1]],[[1.]]),
                lambda:solve({1:([1],[safe])},[1],[1.,1.])):
        try: bad()
        except ValueError: continue
        raise AssertionError('invalid input accepted')
    print('route_ref OK')

if __name__=='__main__': test()
