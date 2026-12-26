"""Read only the signed public opening cache. One fresh DEV authorization per process."""
from ctxss import *
from machine2 import guarded,Game,screen,check,programs
import access,ctx,wide1
from gate1 import inspect_opening
from functools import lru_cache
@lru_cache(None)
def auth():
    assert not (ctx.DL/'lock.json').exists()
    assert hashfile(access.RECEIPT)==opening2()['eligibility_receipts']['receipt']
    dev,entries,_=ctx.authorized('build')
    assert len(dev)==8192 and len(set(dev.values()))==2401
    return dev,entries
def allow(r,part):
    dev,entries=auth()
    k,w=r['entry_key'],r['world_key']
    access.require_dev(dev,k,w)
    assert part in ('build','probe') and r['room'] in ('Weak','Normal') and r['act']=='1'
    assert entries[k]==dict(entry=k,world_key=w,room=r['room'],part=part)
def openings(wanted=None):
    auth();seen=set()
    for part in ('build','probe'):
        p=M/(part+'-all')
        for j,meta in enumerate(read(p/'index.json')['shards']):
            if wanted and not any(r['part']==part and r['shard']==j for r in wanted):continue
            path=p/f'{j}.gz'
            assert hashfile(path)==meta['hash']
            for x in read(path):
                r=x['r'];allow(r,part)
                k=r['entry_key'];assert k not in seen;seen.add(k)
                if wanted and k not in keys_wanted(wanted):continue
                assert x['f']['enc'][:2]==[r['enc'],r['room']]
                yield part,j,x
    if not wanted:assert seen==auth()[0].keys()
def keys_wanted(rows):return {r['entry']for r in rows}
def olddomain(f,g):
    b=f['board']
    return g.enemy in (0,7) and not b['potions'] and set(dict(b['relics']))=={'BurningBlood'} and not b['powers'] and not b['block'] and all(not c['level']and not c['enchantments']for c in f['deck']) and g.count in (Counter({0:5,1:4,2:1,3:1,7:1}),Counter({0:5,1:4,2:1,3:1,7:1,10:1}))
def screen_old(f):
    a=inspect_opening(f);b=screen(f,True)
    ks={c['kind']for c in f['deck']}
    if {'NeowsFury','RageCard'}<=ks and ('FeelNoPainCard'in ks or 'OrnamentalFan'in dict(f['board']['relics'])):b=a
    return a,b
def census():
    auth()
    ref={v['entry']:v for v in read(Z2/'inventory.gz')}
    rows=[]
    for part,j,x in openings():
        r=x['r'];k=r['entry_key'];f=x['f'];b=f['board']
        a,c=screen_old(f);prev=ref.pop(k)
        assert (a,c,r['world_key'],r['room'],part)==tuple(prev[t]for t in ('old','new','world_key','room','part'))
        gap=set(c['missing']);known=all(v.startswith('joint.') or v=='timing.pending-rage' for v in gap)
        vintage=False
        if not gap:
            g=Game(f);check.project(g,g.init,b)
            vintage=olddomain(f,g)
        variants=sorted(v['kind']+'+'*v['level']+str(v['enchantments'] or '') for v in f['deck'])
        row=dict(entry=k,rank=r['rank'],donor=r['world_key'],room=r['room'],enc=r['enc'],part=part,shard=j,
            public=sha(raw(f)),request=sha(raw(x['request'])),cards=variants,rels=sorted(dict(b['relics'])),pots=b['potions'],powers=b['powers'],
            start=[b[z] for z in ('energy','block','hp','max_hp')],old1=a['admit'],wide=c['admit'],rrb=int(vintage),blocks=sorted(gap),complete=known)
        rows.append(row)
    assert not ref
    putss('survey.gz',rows)
    for part in ('build','probe'):
        sub=[r for r in rows if r['part']==part]
        print(part,len(sub),sum(r['rrb']for r in sub),Counter((r['room'],r['wide'])for r in sub))
        print(Counter(tuple(r['blocks'])for r in sub).most_common(22))
        print(Counter(r['enc'] for r in sub if r['blocks']==['joint.roster-effects']))
    print('top decks',Counter(c for r in rows if r['wide']for c in set(r['cards'])).most_common(45))
if __name__=='__main__':
    print(gate());census()
