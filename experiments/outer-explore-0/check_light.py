"""Use only the standard library and the published, anonymous tables. Never read run seeds or models."""
from collections import Counter,defaultdict
from pathlib import Path
import csv,gzip,json
ROOT=Path(__file__).resolve().parent/'results'
def lines(name):
    p=ROOT/name
    with (gzip.open(p,'rt',encoding='utf8') if p.suffix=='.gz' else p.open(encoding='utf8')) as f:
        yield from csv.DictReader(f)
def offer_id(v):return v['id'],v['t'],v['target'],v['slot']
def scores(v):
    cards=json.loads(v['faces']);values=json.loads(v['scores'])
    assert len(values)==4 and len(cards)==3
    winner=values.index(max(values))
    name='skip' if winner==3 else cards[winner][0]
    assert v['chosen']==name and int(v['taken'])==(name==v['target'])
    assert int(v['choice'])==int(v['t']) and v['first_legal']==v['t'] and v['autonomous']=='1'
def main():
    allworlds={r['id']:r for r in lines('worlds.csv.gz')}
    assert len(allworlds)==57613
    full=set(i for i,w in allworlds.items() if w['status'] in ('Death','Boss2Clear'))
    assert len(full)==57595
    pairs={}
    for r in lines('changes.csv.gz'):
        if all(json.loads(r['after'])):pairs.setdefault(r['id'],r['t'])
    assert pairs=={u:r['both_step'] for u,r in allworlds.items() if r['both_step']}
    assert len(pairs)==204
    labels=Counter(r['fate'] for r in allworlds.values())
    assert all(int(r['n'])==labels[r['group']] for r in lines('fates.csv') if r['group'] in labels)
    seen=set();store=set();metrics=Counter();levels=iter(lines('levels.csv.gz'));negative=False
    for v in lines('offers.csv.gz'):
        pre=next(levels);assert offer_id(pre)==offer_id(v)
        own=sum(n==v['target'] for n,*_ in json.loads(pre['pre']))
        assert own==int(v['own'])
        if v['id'] not in full:continue
        if v['source']=='shop':
            for j,pr,g,can,mate,flag in json.loads(v['quotes']):
                key=(v['id'],j,v['slot'])
                assert key not in store
                store.add(key)
            continue
        if v['source']!='standard':continue
        scores(v)
        if not negative:
            try:scores(dict(v,taken=str(1-int(v['taken']))))
            except AssertionError:negative=True
            else:raise AssertionError('wrong choice passed validation')
        if own:continue
        k=v['target'];w=v['id'];held=int(v['mate'])>0
        for mode,tag in [('primary',(w,k)),('first_by_hold',(w,k,held)),('all',offer_id(v))]:
            if tag in seen:continue
            seen.add(tag);key=(mode,k,held)
            metrics[key,'n']+=1;metrics[key,'x']+=int(v['taken'])
    assert next(levels,None)==None and negative
    for row in lines('condition.csv'):
        if row['scope'] not in ('primary','first_by_hold','all'):continue
        for b,label in enumerate(('no','yes')):
            key=(row['scope'],row['target'],bool(b))
            for suffix in ('x','n'):assert int(row[label+'_'+suffix])==metrics[key,suffix]
    acts=defaultdict(list);frames=set()
    for t in lines('triggers.csv'):
        if int(t['loss']):
            assert json.loads(t['chain'])==['self','rupture','gain']
            assert int(t['new_strength'])-int(t['strength'])==int(t['delta'])==int(t['rupture'])
            acts[t['battle']].append(int(t['step']))
    battles={b['battle']:b for b in lines('battles.csv')}
    for row in lines('later_C.csv'):
        bid=row['battle'];t=int(row['t'])
        assert (bid,t) not in frames and t>int(battles[bid]['step'])+min(acts[bid])
        frames.add((bid,t))
    assert len(frames)==69 and len(store)==71125
    assert len(acts)==44 and len(battles)==246
    assert {r['battle'] for r in battles.values() if r['later_C']=='True'}=={b for b,t in frames}
    print('OK',len(full),'complete starts,',len(pairs),'paired,',len(acts),'gain fights,',len(frames),'later C')
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Do not pass -O')
    main()
