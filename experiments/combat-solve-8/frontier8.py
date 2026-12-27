"""Classify the first differing prefix before any subsequent real disclosure."""
from ctx8 import *
from collections import Counter
def compare(name,variants,arm):
    totals=Counter();events=[]
    for z in variants:
        folder,other=z.split('+')
        for p in sorted((Z/'paired'/folder).glob('*.gz'),key=lambda p:int(p.stem)):
            if not int(p.stem):continue
            v=read(p);ref=read(Z/'paired'/other/p.name)
            assert v['key']==ref['key']
            a,b=v['results'][arm],ref['results']['j' if 'j'in ref['results']and 'T'not in ref['results']else 'T']
            totals['all']+=1
            if any(q.get('error')for q in [a,b]):
                totals['failed']+=1;continue
            totals['diff']+=b['loss']-a['loss']
            totals['discard']+=a['discard']
            totals['more']+=sum(q['roots']>40 for q in a['quotes'])
            totals['tail']+=sum(q['best']>=40 for q in a['quotes'])
            totals['moves']+=int(a['tape']!=b['tape'])
            if a['tape']==b['tape']:continue
            t=0
            for u,w in zip(a['quotes'],b['quotes']):
                if u['path']==w['path']:
                    t+=len(u['path']);continue
                assert a['tape'][:t]==b['tape'][:t]
                inserted=not any(c['path']==u['path']for c in w['choices'])
                lost=not any(c['path']==w['path']for c in u['choices'])
                hist='inserted'if inserted else 'lost'if lost else 'race'
                totals[hist]+=1
                events.append(dict(group=folder,j=int(p.stem),key=v['key'],step=t,role=hist,roots=[w['roots'],u['roots']],
                                  old=w['path'],selected=u['path'],positions=[w['best'],u['best']],gain=b['loss']-a['loss']))
                break
            else:raise AssertionError('tape differs without a differing prefix')
    print(name,arm,dict(totals))
    save('study/'+name+'-'+arm+'.gz',dict(arm=arm,groups=variants,totals=dict(totals),events=events))
if __name__=='__main__':
    name,arms,*groups=sys.argv[1:]
    for a in arms:compare(name,groups,a)
