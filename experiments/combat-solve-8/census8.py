"""Public construction cross-classification. No actions or outcome fields."""
from ctx8 import *
def run():
    preflight();bind7()
    stocks=read(Z/'parent.gz')
    out=[];seen=Counter();examples={}
    for (r,f),v in zip(frames(),stocks,strict=True):
        assert v['key']==key(r)
        b=f['board']
        def printed(c):
            if c['cost']==-1:return dict(c,cost=0)
            return c
        deck=Counter(raw(printed(c))for c in f['deck'])
        now=Counter(raw(c)for c in math5.keys(b))
        diff=[list(map(orjson.loads,(a-b).elements()))for a,b in [(deck,now),(now,deck)]]
        def tag(c):return [c['kind'],c['level'],c['cost'],c['keywords'],c['cost_modifiers'],c['enchantments']]
        mod=[[tag(c)for c in part]for part in diff]
        eq=[tag(c)for c in f['deck']if c['enchantments']]
        z=dict(room=r['room'],id=key(r),rank=r['rank'],donor=sha(r['donor'].encode())[:16],prior=v['used'],hold=v['hold'],area=r['enc'],roster=v['roster'],targets=v['targets'],bars=v['bars'],pots=b['potions'],relics=b['relics'],hp=[b['hp'],b['max_hp']],powers=b['powers'],energy=[b['energy'],b['max_energy']],zones=[len(b[k])for k in ['hand','discard','exhaust','top','bottom']],mod=mod,eq=eq,extra=r['extra'],deck=[c['kind']+'+'*c['level']for c in f['deck']],foe=r['foe'])
        out.append(z)
        if not v['hold']:
            for label in v['bars']:
                score=len(v['bars'])
                if label not in examples or examples[label][0]>score:
                    examples[label]=(score,r['rank'])
    assert len(out)==8192 and len(set(t['donor']for t in out))==2401
    save('census.gz',out);save('explore.json',examples)
    for room in ['Normal','Weak']:
        sub=[x for x in out if x['room']==room]
        print(room,Counter(len(z['bars'])for z in sub))
        print('rosters',Counter(tuple(z['roster'])for z in sub if z['foe']not in set(math5.FOES.values())).most_common(20))
        print('combo',Counter(tuple(z['bars'])for z in sub if len(z['bars'])>1).most_common(12))
        print('hold',Counter(z['targets']for z in sub if z['hold']and not z['bars']))
    print('mods',Counter(tuple(c[0]for c in z['mod'][0])for z in out if any(z['mod'])).most_common(14))
    print('enchants',Counter(k for z in out for c in z['eq']for k,n in c[-1]))
if __name__=='__main__':run()
