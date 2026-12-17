"""Count post-claim exposures in the exact RP12 fine-tuning pools. No optimizer or model."""
from base13 import *
sys.path.insert(0,str(E12))
import domain12 as lab
from risk12 import view
from rp_query7 import REGIONS
from rp_recover12 import find

def types(names):
    return set(combinations(sorted(set(names)),2))
def run():
    members=read(verified(12,'membership.json.gz'))
    arms=read(job(12)/'model/information.json.gz')['arms']
    assert arms['Mix-Abs']==arms['Mix-Card']
    for name in ('Mix-Card','Natural-Card','Mix-K4'):
        assert Counter(arms[name])==Counter(v['id'] for v in members if v['pool']==name)
    sets={name:set(v) for name,v in arms.items() if name!='Mix-Abs'}
    sets['union']=set.union(*sets.values())
    historical={};allcards=set()
    for i,key in enumerate(sorted(sets['union'])):
        u=find(key)
        assert u['id']==key and len(u['menus'])==1
        builds=[]
        for j in range(4):
            t=view(u,(j,))
            names=tuple(sorted(v['kind'] for v in t['deck']))
            builds.append((lab.sig(t),names))
            allcards.update(names)
        historical[key]=builds
        if i%5000==0:print('inputs',i,flush=True)
    flags=[];profile=[]
    for name,keys in sets.items():
        builds=set();decks=set();pairs=Counter();cards=set()
        for key in keys:
            for fp,deck in historical[key]:
                builds.add(fp);decks.add(deck);pairs.update(types(deck));cards.update(deck)
        profile.append(dict(pool=name,menus=len(keys),states=len(builds),name_decks=len(decks),types=len(cards),pairs=len(pairs)))
        for r in read(OUT/'inputs0.json.gz'):
            deck=tuple(sorted(r['post_names']))
            fp=r['endpoints'][r['history']]
            absent=set(deck)-cards
            missing=types(deck)-pairs.keys()
            flags.append(dict(pool=name,id=r['id'],seed=r['seed'],size=len(deck),seen=int(fp in builds),
                 name_seen=int(deck in decks),absent_types=sorted(absent),novel=len(missing),
                 pairs=sorted(missing),novel_known=sum(not (set(p)&absent) for p in missing)))
    table('exposure.csv',flags);table('pools.csv',profile)
    print(profile)
    inventory=[]
    for region,string in REGIONS.items():
        for i,kind in enumerate(string.split()):
            e=kind+('_ELITE' if i<3 else '_BOSS')
            row=dict(region=region,enemy=e)
            for name in [*arms,'dev']:
                sub=[a for a in members if a['pool']==('Mix-Card' if name=='Mix-Abs' else name) and a['enemy']==e]
                row[name]=len(sub)
                row[name+'_worlds']=len(set(t['seed'] for t in sub))
            for n in [0,12,11,10]:
                sub=[a for a in read(OUT/f'inputs{n}.json.gz') if e in a['enemies'] and a['seed']!=1841300213]
                key='held' if not n else 'tree'+str(n)
                row[key]=len(sub)
                row[key+'_worlds']=len(set(t['seed'] for t in sub))
            inventory.append(row)
    assert len(inventory)==24
    assert sum(r['held'] for r in inventory)==576
    table('inventory.csv',inventory)
    emit('pool_cost.json',dict(cpu=time.process_time()),WORK)
if __name__=='__main__':run()
