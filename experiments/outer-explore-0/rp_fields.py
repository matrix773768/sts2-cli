"""Cold join of public options with immediately preceding permanent card instances and post-action status."""
from rp_tables import *
from concurrent.futures import ProcessPoolExecutor
from bisect import bisect_left,bisect_right
import gc,re
def setup():gc.disable()
def block(ref):
    part=fast(ref);trace=fast(part['source']);items=[];c=Counter()
    for g,h in zip(trace['rows'],part['rows']):
        if not h['offers']:continue
        all_t=[i for i,d in g['changes']]
        def cards(k):
            return [x for x in (g['changes'][k-1][1] if k else g['initial']) if x[0] in AB]
        raw={v['i']:v for v in g['outside']}
        for v in h['offers']:
            name=v['target'];t=v['t'];source=v['source'];q=raw[t];event=raw[v['choice']];action=event['menu'][event['raw']]
            pre=cards(bisect_left(all_t,t));post=cards(bisect_right(all_t,v['choice']))
            immediate=cards(bisect_left(all_t,v['choice']))
            assert sum(x[0]==name for x in pre)==v['own']
            assert sum(x[0]==name for x in post)==v['own_end']
            assert v['action']==action
            if v['selected']:assert sum(x[0]==name for x in post)>sum(x[0]==name for x in immediate)
            indexes=None
            if 'cards' in q:
                offers=q['bundles'] or [[x[0]] for x in q['cards']]
                indexes=[idx for idx,lst in enumerate(offers) if name in lst]
                assert indexes
                options=set(a for j,a in enumerate(q['menu']) if j!=q['mask'])
                can=[f'PickCardReward {{ idx: Some({idx}) }}' for idx in indexes]
                assert v['legal']==bool(options.intersection(can))
                assert v['taken']==(action in can)
                if len(indexes)>1:c['repeated_name']+=1
                if v['scores']!=None:assert len(v['scores'])==len(q['physical'])
            elif source=='shop':
                assert q['shop']['cards'][v['slot']][0]['kind']==name
            elif source=='grant':
                assert any(x['kind']==name for x in q['grant'])
                picks=[f'GrantDeckCard {{ idx: {i} }}' for i,m in enumerate(q['grant']) if m['kind']==name]
                assert v['taken']==(action in picks)
            else:assert source=='face_reward'
            c['observed']+=1
            if h['status'] in FULL:
                c['full']+=1
                if source=='standard':
                    c['strict']+=1;c['strict_lack_scores']+=v.get('scores')==None
                if source in ('standard','aux','special_pick','bundle','unprojected'):
                    c['reward']+=1;c['reward_lack_scores']+=v.get('scores')==None
                c['source_'+source]+=1
            items.append(dict(id=v['id'],t=t,target=name,slot=v.get('slot'),pre=pre,at_decision=immediate,post=post,indices=indexes,
                real_choice=v['choice'],raw=event['raw'],at_reveal=q['menu'],mask=q['mask'],physical=q.get('physical'),
                field_after=event['after'],card_event=q.get('event'),card_options=q.get('options')))
    return items,c
def main():
    safe();entries=[];counts=Counter()
    with ProcessPoolExecutor(4,initializer=setup) as pool:
        for i,(rs,c) in enumerate(pool.map(block,read(Z/MENU)['parts'])):
            counts.update(c);entries.extend(rs)
            if i%25==0:print(i,counts,flush=True)
    assert len(entries)==counts['observed']==67846
    assert len({(q['id'],q['t'],q['target'],q['slot']) for q in entries})==len(entries)
    print(counts,flush=True)
    light('levels',entries)
    emit('field_counts.json',counts)
if __name__=='__main__':main()
