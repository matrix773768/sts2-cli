"""Read entry evidence only. Never identify a combat card by a repeated placeholder UID.
Store name-based opening proxies separately from the validation loss matrix.
"""
from rp_pack11 import *
from rules11 import number,PATH
from collections import defaultdict
from itertools import combinations
import re

def opening_batch(item):
    t,ref,expected=item
    block=fast(open_pin(ref))
    out=[]
    for v,r in zip(block['records'],expected,strict=True):
        assert (v['a'],v['k'],v['h'],v['label']['net'])==(r['a'],r['k'],'N',r['net'])
        p=v['proof']
        b=p['entry']['initial']['board']
        m=t['moves'][v['a']]
        hand=[a['kind'] for a in b['hand']]
        actions=p['fight']['actions']
        played=None
        if actions:
            step,_,a=actions[0]
            match=re.match(r'PlayCard \{ hand_idx: (\d+),',a)
            if match and step==0 and int(match[1])<len(hand) and b['phase']=='PlayerPlayPhase':
                played=hand[int(match[1])]
        # 'cs' contains turn boundaries, not ordered draw events.
        turn=max([b['turn']]+[x[1]['turn'] for x in p['fight']['cs']])
        out.append([number(m),r['k'],b['phase'],hand,played,int(turn>=3)])
    return out

def openings(g,workers):
    d=observe(g)
    tasks=[];items=[]
    for b in d['blocks']:
        if b['key'][2]!=3 or not b['audit']['ok']:continue
        for c in b['shards']:
            items.append(b['key'][:2])
            tasks.append((c['task'],c['payload'],c['rows']))
    result=defaultdict(list)
    with ProcessPoolExecutor(workers,initializer=gc.disable) as pool:
        for k,v in zip(items,pool.map(opening_batch,tasks,chunksize=2),strict=True):
            result[tuple(k)].extend(v)
    return dict(fold=g,evidence=sha(R/f'observations-{g}.json.gz'),
                rows=[dict(id=i,enemy=e,entries=seqs) for (i,e),seqs in result.items()])

def opening_summary(data,worlds):
    valid={(v['t']['id'],v['e']):v['t'] for w in worlds if w['shared'] for v in w['valid']}
    db=data['roots']['db']
    rows=[]
    for g in 'AB':
        d=frozen('open-'+g+'.json.gz')
        assert d['evidence']==sha(R/f'observations-{g}.json.gz')
        for z in d['rows']:
            key=z['id'],z['enemy']
            if key not in valid:continue
            t=valid[key];u=db[z['id']]
            old=[c['kind'] for c in u['start']['deck']]
            assert len(set((v[0],v[1]) for v in z['entries']))==len(z['entries'])==512
            for short in (0,1):
                cnt=Counter()
                for idx,k,phase,hand,played,third in z['entries']:
                    if third==short:continue
                    cnt['battles']+=1
                    cards=[q['options'][j]['stored']['kind'] for j,q in zip(PATH[idx],u['menus']) if j!=3]
                    seen=[]
                    for c in cards:
                        cnt['taken']+=1
                        if c in old:cnt['old_name']+=1
                        elif cards.count(c)>1:cnt['multiple_new']+=1
                        else:
                            seen.append(c)
                            cnt['distinct']+=1
                            cnt['opening']+=int(c in hand)
                            cnt['first_play']+=int(c==played)
                    for a,b in combinations(seen,2):
                        cnt['pairs']+=1
                        cnt['together']+=int(a in hand and b in hand)
                rows.append(dict(seed=t['seed'],act=t['act'],n=t['n'],enemy=t['enemy'],tier=t['tier'],fold=g,
                    no_turn3=short,**{k:cnt[k] for k in ('battles','taken','old_name','multiple_new','distinct',
                        'opening','first_play','pairs','together')}))
    return rows

if __name__=='__main__':
    gate(300000000,False)
    gc.disable()
    g=sys.argv[1]
    rows=openings(g,int(sys.argv[2]))
    put('open-'+g+'.json.gz',rows)
    print(g,len(rows['rows']),sum(len(t['entries']) for t in rows['rows']),flush=True)
