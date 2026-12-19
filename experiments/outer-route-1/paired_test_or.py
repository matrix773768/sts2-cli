"""Further public-DAG and native bag checks on the engineering ledger only."""
from planner_or import *
from route_ref import frontier
from collections import defaultdict
def allpaths(nodes,i):
    (_,y),kind,children=nodes[i]
    if kind=='Boss':
        assert not children
        return [(i,)]
    return [(i,*p) for j in children for p in allpaths(nodes,j)]
def check_public():
    records=[]
    for s in load(U/'reservation.json')['roles']['pilot'][:4]:
        w=load(U/'measure'/f'{s}-G.gz')['world']
        seen=set()
        for v in w['rows']:
            if v['ov']['kind']!='route' or v['ov_pre']['floor'] in seen:continue
            p=v['ov_pre'];options=p['moves'];a=p['act']
            if not (5<=p['floor']-16*(a-1)<=12) or len(options)<2:continue
            nodes=w['maps'][v['pre']['map']]
            g={i:(r,ch) for i,(_,r,ch) in enumerate(nodes)}
            fr=frontier(g,options)
            static_values=static(p,nodes,options)
            for i,score in zip(options,static_values):
                paths=allpaths(nodes,i)
                totals=[];pairs=set()
                gap=2*max(.60-p['hp']/p['max'],0)
                for path in paths:
                    rooms=[nodes[j][1] for j in path]
                    pairs.add((rooms.count('Elite'),rooms.count('RestSite')))
                    def points(j):
                        (_,y),k,edges=nodes[j]
                        return {'Elite':1-gap,'RestSite':.65+gap,'Unknown':.25,'Shop':min(p['gold']/180,1)*.65,
                                'Treasure':.75,'Boss':0.,'Monster':.38 if y<=8 else .18}[k]
                    totals.append(sum(points(j)*.94**n for n,j in enumerate(path)))
                assert abs(score-max(totals))<1.e-10
                assert set(fr[i])=={x for x in pairs if not any(x!=y and x[0]<=y[0] and x[1]<=y[1] for y in pairs)}
                records.append((s,v['step'],i,len(paths)))
            seen.add(p['floor'])
    return dict(roots=len(records),paths=sum(x[3] for x in records),hash=sig(records))
def bags():
    b=Pools(load(U/'updated.json')['tables'],load(U/'tags.json')['tags'])
    checks=0
    for g in b.names:
        for kind in ['Elite','Weak','Normal']:
            full=b.names[g][kind]
            prevs=([()] if kind!='Normal' else [(v,) for v in b.names[g]['Weak']])
            for past in prevs:
                dist=b.sequence(g,kind,past)
                # Direct recursion without tag grouping. Check the first three conditional marginals.
                def walk(left,prev,n,m):
                    nonlocal checks
                    if n>=3:return
                    if not left:left=full
                    valid=[i for i in left if i!=prev and not b.tags[i].intersection(b.tags.get(prev,()))] or left
                    for e in valid:
                        c[n,e]+=m/len(valid)
                        walk(tuple(x for x in left if x!=e),e,n+1,m/len(valid))
                c=Counter()
                walk(full,past[-1] if past else None,0,1.)
                for j in range(3):
                    for e in full:
                        assert abs(c[j,e]-dict(dist[j]).get(e,0.))<1.e-10
                        checks+=1
    return checks
if __name__=='__main__':
    v=check_public()
    v['bag_probabilities']=bags()
    assert v['roots']>0
    print(v)
    if '--publish' in sys.argv:put(L/'public_checks.json',v)
