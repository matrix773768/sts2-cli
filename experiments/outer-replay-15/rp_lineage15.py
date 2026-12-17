"""Independent eligibility pass from the original verified trajectories, without query helpers."""
from lab15 import *
from rp_pool12 import SOURCE,identity
from rp_recover12 import roster
from check15 import digest,keys
from collections import Counter
import numpy as np,gc
def priority(*args):return digest(['rp15-v1',*args])
def candidates(world,act):
    opening={f['floor']:f['step'] for f in world['ov_fights'] if f['room'] in ('Normal','Elite','Weak')}
    seen=set()
    for r in world['rows']:
        st=r['ov_pre'];f=st['floor']
        if st['act']!=act or st['phase']!='CardReward' or f in seen or f not in opening or opening[f]>=r['step']:continue
        if r['mask'] is not None or not r.get('ov') or r['ov']['kind']!='card':continue
        if any(v[0] in ('LuckyFysh','PaelsWing','BookOfFiveRings','BingBong') for v in st['relics']):continue
        if r['offers']['bundles'] or len(r['offers']['cards'])!=3 or len(r['ov']['candidates'])!=4:continue
        actions=['PickCardReward { idx: Some(%d) }'%j for j in range(3)]+['PickCardReward { idx: None }']
        if r['menu']!=actions:continue
        assert r['action']==world['tape'][r['step']]
        seen.add(f)
        yield r
def verify_window(x,item,slot):
    q=x['meta'];s=q['seed'];n=slot['depth'];a=q['assigned'];g=q['role']
    assert slot['seed']==item['seed']==s and slot['act']==a and slot['pos']==q['pos']
    assert a==q['pos']%2+1 and x['slot']==digest(slot)
    assert item['split']==sha(PLAN)
    if 'file' not in item:
        assert q['status']=='technical' and not x['db']
        return 0
    source=fast(open_pin(item['file']))
    assert source['verified'] and source['seed']==s and item['policy']=='O96-SF8'
    w=source['world'];r=list(candidates(w,a))
    assert len(r)==q['eligible']
    windows=[j for j in range(len(r)-n+1) if len({k['ov_pre']['floor'] for k in r[j:j+n]})==n and
               len({k['ov_pre']['region'] if a==1 else 'Hive' for k in r[j:j+n]})==1]
    assert q['windows']==len(windows)
    if not windows:
        st=max(t['ov_pre']['act'] for t in w['rows'])
        why='unreached' if st<a else ('ended' if st==a and item['status']=='Death' and len(r)<n else 'no_window')
        assert q['status']==why and not x['db']
        return 0
    j=min(windows,key=lambda h:priority('window',g,s,a,h))
    assert q['ordinal']==j
    if q['status']=='excluded':
        assert q['reason'] and not x['db']
        return 0
    u,=x['db']
    assert q['status']=='accepted' and digest(u)==q['digest'] and u['ref']==item['file']
    assert u['start']==r[j]['ov_pre'] and u['step']==r[j]['step'] and u['tape']==w['tape'][:r[j+n-1]['step']]
    assert u['act']==a and u['seed']==s and q['size']==len(u['start']['deck'])
    assert len(u['native'])==sum(4**k for k in range(1,n+1)) and all(len(v)==64 for v in u['native'])
    for z,m in zip(r[j:j+n],u['menus'],strict=True):
        assert m['step']==z['step'] and m['offers']==z['offers']['cards'] and m['ench']==z['offers']['enchant']
        assert m['floor']==z['ov_pre']['floor'] and m['history']==z['action'] and m['skip']==3
        for p,o in enumerate(m['options']):
            before=z['ov_pre']['deck'];after=z['ov']['candidates'][p]['projection']['deck']
            if p==3:assert after==before and o['stored'] is None
            else:assert after==before+[o['stored']] and o['stored']['kind']==m['offers'][p][0]
    assert u['target']==[k['enemy'] for k in slot['regions'][u['region']]]
    return n*4
def validate():
    p=read(PLAN);reg=fast(open_pin(p['registry']))
    raw=set(reg['keys']);actors=set(reg['actors'])
    expected=[identity(s) for g in ('PT','PF','T','F') for s in p['order'][g]]
    assert p['canon']==expected
    for k in ['canon','seed','master','low32']:assert len({v[k] for v in expected})==len(expected)
    reserved={int(q) for q in p['slots']}
    # The combined registry also reserves every allocated origin as a forbidden actor.
    # The actual historical actor set must be read before that augmentation.
    base=fast(J13/'design/prior.json.gz')
    prior=set(base['actors'])
    for q in ('PN','PS','PT','K1','A','B','TA','TB'):
        for v in fast(J13/'design'/f'{q}-questions.json.gz')['keys']:
            assert v['actor'] not in prior and v['key'] in raw
            prior.add(v['actor'])
    assert not prior.intersection(reserved) and reserved<=actors and prior<=actors
    draws=0
    from rp_query7 import ALL
    for g,j in zip(['PT','PF','T','F'],range(4)):
        rejected={v['seed'] for v in p['collisions']}
        base=1865000000+j*100000
        domain=set(range(base,base+4096))-rejected
        assert p['order'][g]==sorted(domain,key=lambda s:priority('slot',g,s))[:10 if j<2 else 192]
        for pos,s in enumerate(p['order'][g]):
            slot=p['slots'][str(s)]
            assert slot['pos']==pos and slot['role']==g and slot['order']==priority('matrix',g,s)
            if g.endswith('T'):
                rng=np.random.Generator(np.random.PCG64(int(priority('survey',g,s)[:16],16)))
                assert slot['uniform']==sorted(rng.choice(64,4,replace=False))
            for region,pair in slot['regions'].items():
                for i,q in enumerate(pair):
                    e=q['enemy']
                    assert e==min(ALL[region][i*3:i*3+3],key=lambda t:priority('enemy',g,s,region,t))
                    for f,letter in zip(q['folds'],'AB',strict=True):
                        assert f['fold']==letter and f['tag'].startswith(f'rp15-v1/{g}/{s}/{e}/{letter}/')
                        assert len(f['pairs'])==4
                        for k,(key,actor) in enumerate(f['pairs']):
                            assert keys(dict(tag=f['tag'],seed=s,enemy=e),k)==(int(key),actor)
                            assert key not in raw and actor not in actors and actor not in reserved
                            raw.add(key);actors.add(actor);draws+=1
    return dict(slots=len(expected),pairs=draws,history=p['past'],rejected=p['collisions'],prior=p['registry']['sha256'])
def run(g):
    gate(0,False)
    tests=validate();p=read(PLAN)
    data=fast(roster(g));src=fast(open_pin(data['source']))
    assert src['plan']==pin(PLAN)
    n=10 if g.startswith('P') else read(RULE)['slots']
    assert [q['seed'] for q in src['items']]==p['order'][g][:n]
    gc.disable();total=0
    for i,(ref,item,row) in enumerate(zip(data['refs'],src['items'],data['meta'],strict=True)):
        x=fast(open_pin(ref))
        assert x['meta']==row
        total+=verify_window(x,item,p['slots'][str(item['seed'])])
        if i%16==15:gc.collect()
    print(g,n,total,Counter(q['status'] for q in data['meta']),flush=True)
    emit('origin-'+g+'.json',dict(registry=tests,source=sha(open_pin(data['source'])),roster=sha(roster(g)),
            seeds=n,checked_options=total,nodes=sum(q.get('nodes',0) for q in data['meta']),
            statuses=Counter(q['status'] for q in data['meta']),code=sha(HERE/'rp_lineage15.py')))
if __name__=='__main__':
    for g in sys.argv[1:]:run(g)
