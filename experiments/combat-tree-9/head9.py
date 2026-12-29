"""Recover mass for the action actually committed in a near tie. No controller edits."""
from tables9 import *
from trace9 import treeproof
def evaluate(nodes,root):
    out=[0.]*15
    def term(d,m):
        out[8]+=m
        for k in range(d,3):out[12+k]+=m
    stack=[(0,root,0,False,1.)]
    while stack:
        i,k,d,cross,m=stack.pop()
        a=nodes[i][5][k];kids=a[5]
        if not kids:
            if a[1]=='terminal':term(d,m)
            else:out[9]+=m
        for l,r,_,_ in a[6]:out[10]+=(r-l)*m
        for l,p,n,*_ in kids:
            y=p*m
            if n==(1<<64)-1:term(d,y);continue
            turn,level,reach,legal,win,acts=nodes[n]
            free=len(acts)>1 and legal>1
            first=not cross and free and turn>nodes[0][0]
            if free:out[d]+=y
            if first:out[7]+=y
            stack.append((n,win,d+free,cross or first,y))
    close(sum(out[8:12]),1.)
    return out
def run(tag):
    cfg=locked(tag)['arms'];bun=bundle();data=[];ties=[];n=Counter()
    with closing(Tree(tag))as host:
        for it,x in labels(tag):
            k=it['slot'];data.append(x)
            for a in 'EDS':
                if not role(x,a):continue
                u=x['arms'][a];z=get(f'{tag}/fixed/{a}/{k}.gz')['result']
                trace=None
                for step,row in enumerate(z['rows']):
                    s=row['s']
                    if not s:continue
                    order=sorted(range(len(s['prices'])),key=lambda i:s['prices'][i][2]);win=s['win']
                    if order[0]==win:continue
                    diff=s['prices'][win][2]-s['prices'][order[0]][2]
                    assert 0<=diff<=1.00001e-9
                    if trace is None:
                        trace=host.ask(**request(it,bun),**cfg[a],trace=True,inspect=True,audit_salt=65537+it['n'])
                        check_again(z,trace,False)
                        n['fights']+=1
                    raw_s=trace['rows'][step]['s']
                    treeproof(raw_s)
                    heads=[]
                    for rank,j in enumerate((win,order[0])):
                        q=evaluate(raw_s['trace'],j)
                        if j in order[:2]:
                            for old,v in zip(s['mass'][order.index(j)],q):close(old,v)
                        heads.append(q)
                        dest=u['mass'][('next'if step else'first')+str(rank)]
                        for h,v in enumerate(q):dest[h]+=v-s['mass'][rank][h]
                    n[a]+=1
                    n['outside_pair']+=win not in order[:2]
                    ties.append(dict(slot=k,arm=a,step=step,actual=win,sorted=order[:2],diff=diff,heads=heads,tree=sha(orjson.dumps(raw_s['trace']))))
            if it['n']%512==511:info('mass',it['n']+1,n)
    assert n['E']==get(f'review/{tag}/flips.json')['flags']['rank1_eps']
    lines=[]
    for name,rows in contrast_group(data):
        for a in 'EDS':
            lines.extend(depth(name,rows,a))
            if a=='E'and (name in CELLS or name in ('ALL','cross')):lines.extend(depth('small-'+name,[v for v in rows if role(v,'S')],a))
    exclusive(DOC/'SELECTED.csv',csvbytes(lines))
    dest=OUT/f'review/{tag}/tie.gz'
    if not dest.exists():write(dest,orjson.dumps(ties))
    assert read(dest)==ties
    info('near ties',n)
if __name__=='__main__':run(sys.argv[1])
