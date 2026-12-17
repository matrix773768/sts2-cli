"""Post-claim identity and exposure audit, independent of predictions or combat outcomes."""
from lab13b import *
from rp_fit13 import resolve,views,ORDER
from rp_native12 import find
from rp_order13 import block
from rp_table12 import emit,table,RES
from collections import Counter,defaultdict
from itertools import combinations
import gc
def states(u):
    for x in views(u,False):
        fp=sig(x)
        deck=sig(x['deck']);build=sig([x['deck'],x['relics']])
        names=tuple(sorted(set(c['kind'] for c in x['deck'])))
        yield fp,deck,build,names
def describe(row):
    u=find(row['id'])
    assert sig(u)==row['digest']
    hist=0
    for m in u['menus']:hist=hist*4+m['history']
    assert len(u['native'])==4**len(u['menus'])
    return dict(id=u['id'],seed=u['seed'],act=u['act'],region=u['region'],floor=u['menus'][0]['floor'],
        size=len(u['start']['deck']),cap=u['start']['max'],history=hist,inputs=row['digest'],native=sig(u['native']),
        cards=[c['kind'] for c in u['start']['deck']],
        offers=[[v['stored']['kind'] if v['stored'] else 'SKIP' for v in m['options']] for m in u['menus']],
        fprints=[s[0] for s in states(u)])
def evaluation():
    z=fast(JOB/'design/unscored.json.gz')
    allrows={}
    for key in ('held','transfer'):
        rows=z[key]
        out=[]
        for i in range(0,len(rows),1 if key=='held' else 2):
            x=rows[i]
            if key=='held':enemies=x['enemies']
            else:
                assert x['id']==rows[i+1]['id']
                enemies=[x['enemy'],rows[i+1]['enemy']]
            assert enemies[0].endswith('_ELITE') and enemies[1].endswith('_BOSS')
            out.append(dict(describe(x),enemies=enemies,window=x.get('window')))
        assert len({r['seed'] for r in out})==len(out)
        allrows[key]=out
    return allrows
def main():
    assert RES==OUT
    gate()
    z=fast(ORDER)
    held=evaluation()
    assert not {v['seed'] for q in held.values() for v in q}&{r['q']['seed'] for r in z['items']+z['dev']}
    gc.disable()
    full=defaultdict(set);decks=set();builds=defaultdict(set);pairs=set();cards=set();cond=set()
    by_source=Counter();per_world=Counter();by_enemy=Counter();profiles=[];density=[];layers=[];membership=[]
    sizes=z['sizes']
    for i,r in enumerate(z['items'],1):
        if not i%500:
            gate()
            gc.collect()
            if i%2000==0:print('exposure',i,flush=True)
        q=r['q'];u=resolve(r)
        assert q['input']==u['keys']['input'] and q['seed']==u['seed']
        by_source[r['source']]+=1;per_world[q['seed']]+=1
        by_enemy[r['source'],q['act'],q['region'],(q['floor']-1)//4,q['enemy']]+=1
        fingerprints=[]
        for fp,deck,build,names in states(u):
            full[fp].add(q['seed']);decks.add(deck);builds[build].add(q['seed'])
            cond.add((fp,q['enemy']));pairs.update(combinations(names,2));cards.update(names)
            fingerprints.append(fp)
        membership.append(dict(index=i,source=r['source'],id=q['id'],act=q['act'],seed=q['seed'],floor=q['floor'],
             enemy=q['enemy'],input=q['input'],menu=q['public'],permanent=q['deck'],build=q['build'],post=fingerprints,
             task=r['task'],receipt=r['receipt']['sha256']))
        if i not in sizes:continue
        level=str(i*4)
        group=next(s for s in z['stats'] if s['menus']==i)
        assert group['worlds']==len(per_world)
        profiles.append(dict(labels=i*4,menus=i,worlds=len(per_world),old=by_source['old'],fresh=by_source['new'],
             min_per_world=min(per_world.values()),max_per_world=max(per_world.values()),inputs=group['inputs'],
             before_deck=group['deck'],before_build=group['builds'],after_deck=len(decks),after_build=len(builds),
             shared_builds=sum(len(v)>1 for v in builds.values()),after_public=len(full),
             shared_public=sum(len(v)>1 for v in full.values()),shared_public_visits=sum(len(full[x])>1 for r0 in membership for x in r0['post']),
             unique_enemy_query=len(cond),types=len(cards),pairs=len(pairs),stratum_tv=group['variation']))
        density.extend(dict(labels=level,source=k[0],act=k[1],region=k[2],window=k[3],enemy=k[4],menus=v)
                       for k,v in sorted(by_enemy.items()))
        layers.extend(dict(labels=level,source=b[0],act=b[1],region=b[2],window=b[3],tier=b[4],actual=a,expected=e)
                      for b,a,e in group['allocation'])
        for records in held.values():
            for row in records:
                endpoints=list(states(find(row['id'])))
                assert [v[0] for v in endpoints]==row['fprints']
                row.setdefault('exposure',{})[level]=dict(
                    known=[int(v[0] in full) for v in endpoints],
                    pair=[int(any(p not in pairs for p in combinations(v[-1],2))) for v in endpoints],
                    type=[int(not set(v[-1])<=cards) for v in endpoints])
    print(profiles,flush=True)
    table('profiles.csv',profiles)
    table('composition.csv',density)
    table('layers.csv',layers)
    emit('membership.json.gz',membership)
    emit('roots.json.gz',held)
if __name__=='__main__':main()
