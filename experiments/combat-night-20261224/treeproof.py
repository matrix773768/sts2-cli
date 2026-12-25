"""Certify full native enumeration only where EVERY legal action is witnessed up to a real boundary."""
from nbase import *
def inventory(z):
    g=z['nplan'];nodes=defaultdict(set);links={};term={};edges={}
    for rec in g['edges']:
        x=tuple(rec[1]);assert x not in edges and x[-1]in rec[-1]
        edges[x]=rec
        nodes[x[:-1]].add(x[-1])
        assert links.setdefault(x[:-1],rec[-1])==rec[-1]
    for _,v,kind in g['stops']:
        replay=tuple(v)
        assert replay in edges and replay not in term
        term[replay]=kind
    assert len(edges)==z['stats']['steps'] and not (set(nodes)&set(term))
    assert set(edges)|{()}==set(nodes)|set(term)
    miss=sum(len(set(links[k])-q) for k,q in nodes.items())
    unresolved=sum(s not in ['unknown_draw','mechanism_rng','C','terminal']for s in term.values())
    good=miss+unresolved==0 and len(edges)>0
    return good,dict(edges=len(edges),decisions=len(nodes),leaves=len(term),missing=miss,stops=Counter(term.values()),
            unhandled=unresolved,options=z['count'],order=sorted(set(map(len,edges))))
def audit(tag,arms):
    p=T/'roots'/tag;roster=read(p/'roster.gz')
    n=read(p/'lock.json')['detail']
    pairs=Counter();examples=[]
    for i,r in enumerate(roster[:n]):
        results=[];good=0;v=None
        for arm in arms:
            f=p/'full'/f'{i}-{arm}.gz';z=read(f)['world']['search_log'][0]
            t,h=inventory(z)
            if t:good+=1
            results.append([arm,t,h])
            if t:
                plan=z['nplan']
                a=sorted([path,kind]for _,path,kind in plan['stops'])
                if v is not None:assert v==a
                v=a
        rank=results[0][2]['edges']
        reason='partial' if good<len(arms)else ('rng-front' if any(results[0][2]['stops'][s] for s in ['unknown_draw','mechanism_rng'])else 'deterministic')
        pairs[reason]+=1
        examples.append(dict(i=i,cell=r['cell'],enc=r['enc'],size=rank,kind=reason,both=results))
    put(p/'tree.gz',dict(static=fh(Path(__file__)),rows=examples,count=pairs));print(pairs)
    for x in sorted((x for x in examples if x['kind']=='deterministic'),key=lambda x:-x['size'])[:4]:
        print(x['i'],x['enc'],x['both'][0])
if __name__=='__main__':audit(sys.argv[1],sys.argv[2:])
