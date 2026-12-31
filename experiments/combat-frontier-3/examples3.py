"""Produce readable first-action and later-payment witnesses from the recorded trajectories."""
from lab3 import *
import re
def act(x):
    b,m,_=x['state'];text=m[x['a']]
    q=re.search(r'hand_idx: (\d+)',text);t=re.search(r'target: Some\((\d+)\)',text)
    return b['hand'][int(q[1])]['kind']+('>'+t[1]if t else '')if q else text
def examples():
    cases=[]
    for j,keys in [(0,[3,6,14]),(6,[2,10]),(33,[9,10])]:
        for k in keys:
            for u in [0,1]:
                a=get(W/f'recheck/{j}-{k}-{u}-F.gz');y=a['result']
                for turn in sorted({q['turn']for q in y['log']}):
                    index=[i for i,p in enumerate(y['log'])if p['turn']==turn]
                    b=y['log'][index[0]]['state'][0]
                    cases.append(dict(j=j,k=k,u=u,turn=turn,life=b['hp'],guard=b['block'],energy=b['energy'],
                     opponents=' '.join(str(q['hp'])for q in b['enemies']),incoming=' '.join(str(t[0]*t[1])if(t:=q['attack'])else '0'for q in b['enemies']),
                     hand=' '.join(x['kind']for x in b['hand']),pins=' '.join(x['kind']for x in b['top']),
                     moves=' '.join(act(y['log'][i])for i in index),fee=sum(y['fees'][i]for i in index),settled=y['settled']))
    table('REVEALS',cases)
def extreme():
    a=rows(D/'MIGRATION.csv')
    worst=min(a,key=lambda x:float(x['FT']));best=max(a,key=lambda x:float(x['FT']))
    flip=[x for x in a if int(x['T'])>0 and int(x['F'])==0]
    saved=[x for x in a if int(x['T'])==0 and int(x['F'])>0]
    lookup=[worst,best]+([min(flip,key=lambda x:int(x['FT']))]if flip else [])+([max(saved,key=lambda x:int(x['FT']))]if saved else [])
    big=max(a,key=lambda x:float(x['ratio']));lookup.append(big);out=[]
    for j in dict.fromkeys(int(t['j'])for t in lookup):
        for m in ['F','T','U','A']:
            p=get(W/f'trial/0-{j}-{m}.gz');z=p['result']
            v=get(HOST/f'proof/trial/{j}-{m}.gz')['result']
            commands=v['proof']['binding']['actions']
            for i,cmd in enumerate(commands):
                q=z['log'][i]if m!='T'else {}
                out.append(dict(j=j,m=m,enc=p['enc'][0],i=i,action=act(q)if q else cmd,idx=v['tape'][i],
                    turn=q.get('turn',''),hp=q.get('hp',''),due=sum(e['attack'][0]*e['attack'][1]for e in q['state'][0]['enemies']if e['hp']and e['attack'])if q else '',
                    foes=' '.join(str(e['hp'])for e in q['state'][0]['enemies'])if q else '',fee=v['fees'][i],price=q.get('value',''),settled=z['settled']))
    table('EXTREMES',out)
def supply():
    result=[]
    for row in rows(D/'WITNESS.csv'):
        j=int(row['j']);i=int(row['i']);m=row['m']
        x=get(W/f'witness/{j}-{i}-{m}.gz')['expanded']
        paths=get(W/f'witness/{j}-{i}-{m}-paths.gz')
        stage={tuple(q['node']):q for q in x['detail']if'node'in q}
        leaves={tuple(q['path']):q for q in x['detail']if'path'in q}
        for a,charge,quote,word in x['rank']:
            for k,chain in enumerate(paths[str(a)]):
                q=tuple(chain[-1]);leaf=leaves.get(q,{})
                origin=leaf.get('origin',{})
                result.append(dict(j=j,i=i,m=m,choice=x['a'],a=a,k=k,quote=quote,now=charge,
                     path=' '.join(map(str,q[::2])),actual=sum(stage[tuple(p)]['fee']for p in chain),death=int(stage[q]['death']),
                     hand=' '.join(v['kind']for v in origin.get('hand',[])),pins=' '.join(v['kind']for v in origin.get('top',[])),
                     bag=' '.join(f"{v['kind']}*{n}"for v,n in origin.get('bag',[])),finish=leaf.get('finish',''),instant=leaf.get('now',''),
                     next_hp=leaf.get('left',''),law=' '.join(f'{v:.3f}'for v in leaf.get('later',[])),leaf=leaf.get('total','')))
    record(W/'traces.gz',result)
    table('TRACES',[x for x in result if x['j']in (0,6,33,39)and x['m']in ('F','U')and x['i']==0])
if __name__=='__main__':
    for job in sys.argv[1:]:{'examples':examples,'supply':supply,'extreme':extreme}[job]()
