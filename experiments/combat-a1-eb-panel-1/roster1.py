"""Independent top-k check over the ordered per-world records, including rejected arrivals."""
from identity1 import *
import orjson
def frame_hash(f):
    return sha(orjson.dumps(f,option=orjson.OPT_SORT_KEYS))
def first_frame(z,r):
    p,f=r['prefix'],r['frame'];b=f['board'];snapshot=p['public']
    assert set(r)=={'prefix','index','frame','key','public','donor'}
    assert set(p)=={'seed','act','enc','floor','room','boss','entry','public','prefix','expected','idx','hash'}
    assert set(p['expected'])=={'floor','enc','room','boss','before'}
    assert all(p['expected'][k]==p[k]for k in ('floor','enc','room','boss'))
    assert p['seed']==z['seed']and p['hash']==sha(raw([z['seed'],p['prefix']]))
    assert z['index']==r['index']and r['key']==str(z['index'])+'_'+str(p['idx'])
    assert r['donor']==anonymous(z) and frame_hash(f)==r['public']
    assert p['room']==STRATA[p['enc']][0] and f['enc'][:2]==[p['enc'],p['room']]
    assert p['act']==snapshot['act']==1 and snapshot['ascension']==10 and snapshot['floor']==p['floor']
    assert f['deck']==snapshot['deck']and 0<p['entry']==b['hp']<=b['max_hp']and b['turn']==1
    assert b['enemies']and all('intent'in a and 'visible_intents'in a for a in b['enemies'])
    assert f['menu']and len(f['menu'])==len(f['detail'])
    cards={c['kind'] for c in f['deck']}
    assert 'ExpectAFight'not in cards or ('HellraiserCard'not in cards and 'PowerPotion'not in b['potions'])
    return p['idx'],p['enc'],r['public']
def census(m,reg):
    assert m['registry']==digest(native.REG)
    n=m['donors_scanned'];q=m['quota']
    assert n==len(m['donor_files'])and n<=len(reg['plan'])
    assert sorted(p.name for p in (OUT/'acquired').glob('*.gz'))==[f'{i:04}.gz'for i in range(n)]
    history=defaultdict(list);arrivals=Counter();cuts=Counter();losses=set();held=set()
    for i,stamp in enumerate(m['donor_files']):
        z=reg['plan'][i];path=OUT/f'acquired/{i:04}.gz'
        assert digest(path)==stamp
        piece=read(path);a=piece['acquisition']
        assert a['cap']==192 and a['verified']=='FULL' and a['elapsed_ns']>0 and a['version']=='0.113.0'
        assert piece['index']==i and piece['registry']==m['registry']and re.fullmatch('[a-f0-9]{64}',piece['proof'])
        rows=[first_frame(z,r)for r in piece['rows']]
        ks=[k for k,_,_ in rows];assert ks==sorted(set(ks))
        for r in piece['blocked']:
            assert r['blocked']and STRATA[r['enc']][0]==r['room']and r['donor']==anonymous(z)
            arrivals[r['enc']]+=1;cuts['quarantine']+=1;ks.append(r['k']);held.add((i,r['k']))
        assert sorted(set(ks))==sorted(ks)==a['reached']
        if a['loss']is not None:
            assert a['run_status']=='Death'and a['loss']==max(ks)
            losses.add((i,a['loss']))
        boss=[k for k,e,_ in rows if STRATA[e][0]=='Boss']+[r['k']for r in piece['blocked']if r['room']=='Boss']
        assert not boss or boss==[max(ks)]
        for k,e,h in rows:
            history[e].append((i,k,h));arrivals[e]+=1
    expect=[];available={};required=0
    for e,(room,code)in STRATA.items():
        unique={}
        for i,k,h in sorted(history[e]):
            master=reg['plan'][i]['master']
            if master in unique:cuts['same_master_same_encounter']+=1
            else:unique[master]=(i,k,h)
        available[e]=min(len(unique),64)
        if len(unique)>64:cuts['quota_full']+=len(unique)-64
        for rank,(i,k,h)in enumerate(list(unique.values())[:q],1):
            expect.append(dict(slot=f'{code}-{rank:03}',room=room,enc=e,rank=rank,donor=anonymous(reg['plan'][i]),index=i,k=k,public=h))
            required=max(required,i+1)
    assert q==max(t for t in (8,16,32,64) if t<=min(available.values()))
    assert n==(required if q==64 else 2048)
    assert sorted(expect,key=lambda r:r['slot'])==m['rows'] and m['available']==available
    assert m['reached']==dict(arrivals)and m['excluded']==dict(cuts)and m['unused']==sum(available.values())-len(expect)
    assert len(expect)==12*q==len({(r['index'],r['k'])for r in expect})==len({(r['donor'],r['enc'])for r in expect})
    assert sum(arrivals.values())==sum(cuts.values())+sum(available.values())
    elite,boss=({r['index']for r in expect if r['room']==room}for room in ('Elite','Boss'))
    assert len(boss)==6*q
    selected={(r['index'],r['k'])for r in expect}
    return dict(acquired=n,arrivals=sum(arrivals.values()),cuts=cuts,kept=len(expect),distinct=len(elite|boss),
        elite=len(elite),boss=len(boss),shared=len(elite&boss),last_loss=len(losses),last_loss_selected=len(selected&losses),
        last_loss_held=len(held&losses),public_repeats=len(expect)-len({r['public']for r in expect}))
