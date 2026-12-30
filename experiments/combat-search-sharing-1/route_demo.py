"""Offline replay of local ordering. The script asks for one rule edge at a time
from a logged response table. It does not simulate an entire combat or train."""
from collections import Counter
from pathlib import Path
import json,sys

def hand_tree(row):
    if row is None:return None
    legal={}
    for node,(prev,j,label,rate,outcome,cost,hp)in enumerate(row['rows'],1):
        legal.setdefault(prev,[]).append((j,label,rate,node,outcome,cost,hp))
    for pool in legal.values():pool.sort(key=lambda q:(-q[2],q[0]))
    return Counter(tuple(x)for x in row['hand']),legal

def allowed(hand,advice):
    wants=Counter()
    for item in advice:
        if item=='end':continue
        kind,level,cost,_,_=item.split(':')
        wants[kind,int(level),int(cost)]+=1
    return not(wants-hand)

def probe(root,advice,cap):
    # Read the local ordering fields first. Only consume the transition
    # result after checking that the remaining budget buys this edge.
    calls=0
    def visit(parent,guide):
        nonlocal calls
        order=root.get(parent,[])
        if guide:order=sorted(order,key=lambda edge:edge[1]!=guide[0])
        for edge in order:
            if calls==cap:break
            calls+=1
            move,key,_,node,outcome,spent,hp=edge
            if spent>0:continue
            if outcome in ('win','safe'):
                return [move],[key]
            if outcome=='next':
                rest=guide[1:]if guide and guide[0]==key else []
                result=visit(node,rest)
                if result:
                    path,script=result
                    return [move]+path,[key]+script
        return None
    result=visit(0,advice)
    path,labels=result if result else ([],[])
    return calls,path,labels

def batch(law,cap,mode):
    order=sorted(range(len(law)),key=lambda j:-law[j]['p'])
    calls=[0]*len(order)
    paths=[[]for _ in order]
    hints=[];denied=[]
    for i in order:
        row=law[i]['parsed']
        if row is None:continue
        hand,tree=row
        advice=hints if mode else []
        if mode==2 and advice and not allowed(hand,advice):
            denied.append(i)
            advice=[]
        calls[i],paths[i],script=probe(tree,advice,cap)
        if script:hints=script
    return calls,paths,denied

def prepare(rows):
    return [dict(p=p,parsed=hand_tree(row))for p,row in rows]

def run(exhibits):
    for case in exhibits:
        data=prepare(case['rows'])
        print(case['key'],'budget',case['cap'],'target',case['target'])
        assert abs(sum(x['p']for x in data)-1.)<1.e-8
        j=case['target']
        for mode,method in enumerate(('direct','script','requirements')):
            calls,paths,denied=batch(data,case['cap'],mode)
            assert [calls,paths]==case['expected'][mode]
            print(method,'calls',calls[j],'path',paths[j],'screened',j in denied,
                'total calls',sum(calls),'mass',round(sum(d['p']for d,p in zip(data,paths)if p),6))
if __name__=='__main__':
    f=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).resolve().parents[2]/'docs'/'combat-search-sharing-1'/'ROUTE_EXAMPLE.json'
    run(json.loads(f.read_text(encoding='utf8')))
