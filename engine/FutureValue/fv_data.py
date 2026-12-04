"""Source-world partitioning and exact history validation for mechanism sidecars."""

import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

from fv_contract import ARCHIVED, ORIGIN, OUT, RAW, RESERVE, bindings, check_seeds, freeze, read, sha, write
from fv_runtime import engine_stamp, simulate
from host import cpu_seconds

ZONES=('hand','play','discard','exhaust','top','bottom')


def unpack(board,cards):
    return dict(board,**{z:[cards[i] for i in board[z]] for z in ZONES},bag=[[cards[i],n] for i,n in board['bag']])


def content_without_time(packet):
    return {k:v for k,v in packet.items() if k!='times'}


def packet_counts(board, packet, counts):
    counts['C']+=1
    n=packet.get('draw')
    counts['probability_present']+=n is not None
    if n is not None:
        counts['requested_draw_cards']+=n
        counts['available_types']+=packet['available_types']
        counts['has_reshuffle']+=bool(packet['shuffle'][1])
        counts['known_top']+=bool(packet['guaranteed_top'])
        counts['has_retained']+=bool(packet['retained'])
    if packet.get('missing'):
        counts['setup_'+packet['missing']]+=1
    counts['ready']+=packet.get('setup') is not None
    available=False
    for group in packet['groups']:
        counts['selected_groups']+=1
        assert 0<=group['prob']<=1 and len(group['actions'])<=(group['legal'] or 0)
        counts['guaranteed_selected']+=group['prob']==1.0
        counts['unknown_legal']+=group['legal'] is None
        counts['unplayable']+=group['legal']==0
        counts['untried_targets']+=max(0,(group['legal'] or 0)-len(group['actions']))
        for action in group['actions']:
            counts['tried_targets']+=1
            if action['missing']:
                assert action['effect'] is None
                counts['action_'+action['missing']]+=1
            else:
                assert action['effect'] is not None
                counts['priced_mechanisms']+=1
                available=True
    counts['any_effect']+=available
    counts['native_transitions']+=packet['transitions']
    for name,duration in zip(('setup_ns','screen_ns','play_ns','projection_ns'),packet['times'],strict=True):
        counts[name]+=duration


def replay_archive(path, challenge=False):
    src=read(path)
    seeds=[w['world'] for w in src]
    check_seeds(seeds)
    start,count=ARCHIVED[path.parent.name]
    assert all(start<=seed<start+count for seed in seeds)
    replay=simulate([dict(seed=w['world'],physical=w['tape'],future_replay=True,perturb_packets=challenge) for w in src])
    packed=[]
    counts=Counter()
    for world,result in zip(src,replay,strict=True):
        source_decks=dict(result['decks'])
        draws=defaultdict(list)
        for step,n in result['draws']:
            draws[step].append(n)
        assert world['world']==result['world'] and result['actions']==len(world['tape'])
        assert result['settled']==[[f['actions'][-1][0],f['hp'],f['win']] for f in world['settled']],world['world']
        tail=result['settled'][-1][0] if result['settled'] else -1
        reached=[(t,b,p,pins) for t,(b,p,pins) in result['cs'] if t<=tail]
        ix=0
        sidecars=[]
        for fight in world['settled']:
            cards=world['cards']
            deck=[cards[i] for i in fight['deck']]
            recorded=source_decks[fight['entry_step']]
            assert deck==recorded,(world['world'],fight['entry_step'],'combat entrance deck')
            packs=[]
            for step,archived in fight['cs']:
                t,board,packet,legacy_pins=reached[ix]
                old=unpack(archived,cards)
                changed={k:board[k] for k in legacy_pins if old.get(k)==legacy_pins[k] and old[k]!=board[k]}
                if changed:
                    counts['canonical_live_pin_C']+=1
                    packet['_base_update']=changed
                if t!=step or old|changed!=board:
                    diff={k:[old.get(k),board.get(k)] for k in (*old,*board) if (old|changed).get(k)!=board.get(k)}
                    write(OUT/f'c-mismatch-{world["world"]}-{step}.json',dict(source=bindings(path),step=step,replay_step=t,differences=diff))
                    raise AssertionError((world['world'],step,list(diff)))
                ix+=1
                packet_counts(old,packet,counts)
                if 'draw' in packet:
                    counts['native_draw_count_same']+=packet['draw'] in draws[step]
                    counts['native_draw_count_different']+=packet['draw'] not in draws[step]
                packs.append(packet)
            counts['battles']+=1
            sidecars.append(packs)
        assert ix==len(reached),(world['world'],ix,len(reached))
        counts['excluded_open_C']+=len(result['cs'])-ix
        counts['worlds']+=1
        counts['physical_actions']+=result['actions']
        packed.append(dict(world=world['world'],battles=sidecars))
    return dict(source=bindings(path),worlds=packed,counts=dict(counts),native_verified=True,challenge=challenge,exe=engine_stamp())


def archive_sources(split,limit):
    paths=[]
    fights=0
    for path in sorted((ORIGIN/split).glob('*.json.gz')):
        if limit is not None and fights>=limit:break
        row=read(path)
        fights+=sum(len(w['settled']) for w in row)
        paths.append(path)
    assert paths and (limit is None or fights>=limit),(split,limit,fights)
    return paths


def cached(path):
    dest=feature_path(path)
    if dest.exists():
        result=read(dest)
        assert result['native_verified'] and not result['challenge'] and result['exe']==engine_stamp()
        assert result['source']['sha256']==sha(path)
    else:
        if time.time()>=RESERVE-30:
            raise RuntimeError('REP-12F feature cutoff reached')
        result=replay_archive(path)
        write(dest,result)
    return dict(source=result['source'], counts=result['counts'], artifact=bindings(dest))


def distribute(split,limit=None):
    paths=archive_sources(split,limit)
    start=time.perf_counter()
    cpu=cpu_seconds()
    blocks=[]
    new=sum(not feature_path(path).exists() for path in paths)
    key=f'{split}-{limit or "all"}'
    with ThreadPoolExecutor(max_workers=16) as pool:
        for block in pool.map(cached,paths):
            blocks.append(block)
            if len(blocks)%64==0:print(key,len(blocks),'/',len(paths),flush=True)
    counts=sum((Counter(a['counts']) for a in blocks),Counter())
    clock=dict(wall=time.perf_counter()-start,cpu=cpu_seconds()-cpu,new_native_shards=new,blocks=len(blocks))
    index=RAW/'indices'/(key+'.json.gz')
    write(index,dict(split=split, training_limit=limit,blocks=blocks,totals=dict(counts),exe=engine_stamp(),all_verified=True))
    write(OUT/('inventory-'+key+'.json'),dict(index=bindings(index),coverage=dict(counts),clock=clock,training_limit=limit))
    print(key,dict(counts),clock,flush=True)


def feature_path(path):
    return RAW/'features'/engine_stamp()[:12]/path.parent.name/path.name


def main(task,limit=None):
    freeze()
    if task=='gate':
        witness=replay_archive(ORIGIN/'dev'/'4210000000.json.gz',True)
        other=replay_archive(ORIGIN/'dev'/'4210000008.json.gz',True)
        dst=RAW/'spectape-witness.json.gz'
        write(dst,[witness,other])
        counters=Counter(witness['counts'])+Counter(other['counts'])
        assert counters['ready']>0 and counters['any_effect']>0 and counters['probability_present']>0
        write(OUT/'tape-gate.json',dict(passed=True,native=engine_stamp(),coverage=dict(counters),fixture=bindings(dst),
              checks=['full native physical tape','actual labels','all C boards','combat entrance deck','hidden RNG and order perturbation']))
        print(dict(counters),flush=True)
    else:
        gate=read(OUT/'tape-gate.json')
        assert gate['passed'] and gate['native']==engine_stamp()
        distribute(task,limit)
