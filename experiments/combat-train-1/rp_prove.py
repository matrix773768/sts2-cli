"""Independently walk donor receipts, entry hash order, per-battle proofs and resource ledgers."""
from session import *
from statistics import fmean
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json,gc
def key(*parts):
    return hashlib.sha256(json.dumps(parts,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def key_pair(s,at):
    pre=('conditional-sample',f'{s}:{at}','actual-intervention')
    return [int.from_bytes(hashlib.blake2b(repr(pre+(j,)).encode(),person=b'REP18_CHANCE0',digest_size=16).digest()[:8],'little')>>1 for j in (0,1)]
def donor(row):
    import gc
    gc.disable()  # JSON objects never contain cycles. Drop by refcount before next receipt.
    s,ref,choices,ok=row;bundle=obj(open_pin(ref));rec=bundle['record']
    v=rec['data'];w=v['world'];assert v['verified'] and v['verification']=='FULL' and not v['scoring']['adapted']
    assert s==v['seed']==bundle['seed']==w['world']
    assert v['proof']['outside'] and v['proof']['actual'] and not v['result']['invalid']
    eligible=[(j,q['room'],q['start'],q['encounter']) for j,q in enumerate(rec['entries'])]
    assert eligible==list(map(tuple,choices))
    assert len(eligible)==len([f for f in w['ov_fights'] if f['entry']['act']==2 and f['room'] in TIERS])
    assert [x['seed'] for x in rec['entries']]==[s]*len(eligible)
    minimal=[{k:t[k] for k in ('seed','room','start','public','actual')} for t in rec['entries']]
    blob=stable(R/'examined'/f'{s}.json.gz',dict(original=ref,entries=minimal,status=v['status']))
    return s,blob,eligible
def verify_one(pair,models):
    import gc
    gc.disable()  # JSON objects never contain cycles. Drop by refcount before next receipt.
    q,ref=pair
    audited=q.pop('examined',None)
    b=obj(open_pin(ref));assert b['item']==q
    if len(models)==13 and 'W400' in models:
        entry=obj(open_pin(q['parent']))['record']['entries'][q['j']]
    else:
        raw=obj(open_pin(audited))
        assert raw['original']==q['parent']
        entry=raw['entries'][q['j']]
    s=q['seed'];g=q['room'];k=q['start'];assert (s,g,k)==(entry['seed'],entry['room'],entry['start'])
    first=entry['public'];ar=b['answers'];assert sorted(ar)==sorted(models)
    records=[]
    for n,a in ar.items():
        w=a['world'];f,=w['settled'];p=a['proof'];i=a['info'];r=a['resource_proof']
        assert a['tensor']==models[n] and a['version']==n and a['certified']
        assert i['arm']=='B2-NBC' and not i['invalid'] and not i['c_receipts']
        assert p['status']=='verified' and all(f[j]==p[j] for j in ('entry','hp','win','potions','after','cs'))
        assert [v[2] for v in f['actions']]==p['actions']
        assert w['tape']==[v[1] for v in f['actions']]==i['tape']
        assert w['audit_root_public']==ar['P0']['world']['audit_root_public']
        assert first==w['ov_fights'][0]['entry'] and first['deck']==w['audit_root_public']['deck']
        assert r['steps']==k+len(w['tape']) and r['end']==w['ov_end']
        assert f['room']==g and f['entry']==entry['actual']['entry_hp'] and f['before']==entry['actual']['before']
        if n=='P0':
            assert [x[1:] for x in f['actions']]==entry['actual']['actions']
            assert all(f[h]==entry['actual'][h] for h in ('hp','after','win','potions'))
        lane='B40' if n=='P0' else n
        if a['lanes']:assert set(a['lanes'])=={f'{lane}/2/{g}/det',f'{lane}/2/{g}/inner'}
        queries={x['step']:x for x in w['search_log'] if 'scores' in x}
        receipts=i['b_receipts'];submitted=applied=predictions=0
        for offer in receipts:
            t=offer['step'];samples=offer['samples']
            assert [x['key'] for x in samples]==key_pair(s,t+k)
            for z in samples:
                if 'failure' in z:
                    assert not z['verified']
                    continue
                assert z['verified'] and z['proof']['status'] in ('verified','verified_first_c')
                assert len(z['actions'])==z['physical'] and z['actions'][0][1]==offer['actor']
                submitted+=1
                if z['status']=='FirstC':
                    assert z['first_c']['step']==z['physical']-1
                    predictions+=1
                else:assert z['quote']==z['terminal']['hp']
            price=fmean(z['quote'] for z in samples) if all(z['verified'] for z in samples) else None
            assert price==offer['quote']
            assert (price is not None and queries[t]['scores'][offer['chosen']]-price>1)==offer['applied']
            applied+=offer['applied']
        assert a['conditional']['submitted']==submitted
        assert a['lanes'].get(f'{lane}/2/{g}/inner',0)==len(receipts)*2
        assert a['lanes'].get(f'{lane}/2/{g}/det',0)==len(queries)
        def tail(inv):
            return {k:(v,h) for k,v,h in inv['native_counters']}.get('LizardTail')
        end=r['end'];liz=int(tail(first) in ((0,True),(None,True)) and tail(end)!=None and tail(end)[0]==1)
        fairy=sum((1 if row is first else -1)*row['potions'].count('FairyInABottle') for row in [first,end])
        assert f['potions']==sum(u[2].startswith('DrinkPotion') for u in f['actions'])
        records.append(dict(name=n,seed=s,room=g,entry=k,Y=f['hp'] if f['win'] else 0,win=int(f['win']),potions=f['potions'],
             fairy=fairy,lizard=liz,applied=applied,quotes=len(receipts),C=len(f['cs']),det=len(queries),submitted=submitted,
             inner=2*len(receipts),inner_predictions=predictions,tape=int(w['tape']!=ar['P0']['world']['tape']),
             cpu=a['cpu_ns']/1e9,wall=a['wall'],forward=a['summary']['c_forward_ns']/1e9))
    return records
def main():
    guard(late=True);pr=read(R/'played.json');f=obj(open_pin(pr['frozen']));p=read(open_pin(f['plan']))
    verify_code(p['code'])
    survey=obj(open_pin(f['parents']));src=survey['parents']
    assert [r[0] for r in src]==obj(open_pin(p['registry']))['roles']['confirmation'][:p['level']['donors']]
    names={n:c['hash'] for n,c in read(open_pin(f['cold']))['selection'].items()}
    # The unmodified B40 tensors must match the engineering comparison lane.
    proof=read(open_pin(p['native']));example=obj(open_pin(read(open_pin(proof['pilot']))['raw'][0]))
    names['P0']=example['answers']['P0']['tensor']
    assert example['answers']['W400']['tensor']==names['P0']
    assert len(set(names.values()))==13
    complete=[];counts=Counter();eligible=defaultdict(lambda:defaultdict(list))
    with ProcessPoolExecutor(4) as pool:
        checks=obj(R/'checked.json.gz')
        assert checks['survey']==f['parents'] and checks['reader']==sha(Path(__file__))
        inspected={}
        for (s,blob,options),parent in zip(checks['verified'],src,strict=True):
            assert s==parent[0] and options==parent[2]
            inspected[s]=blob
            counts[obj(open_pin(blob))['status']]+=1
            for j,g,step,enc in options:eligible[g][s].append((step,j))
        want={}
        for g in TIERS:
            a=eligible[g];assert len(a)==survey['counts'][g]
            for s in sorted(a,key=lambda v:(key('CT1-root-v1',g,v),v))[:p['level']['per']]:
                want[s,g]=min(a[s],key=lambda v:(key('CT1-root-v1',g,s,v[0]),v))
        assert {(v['seed'],v['room']):(v['start'],v['j']) for v in f['entries']}==want
        for v in f['entries']:
            assert v['order']==sorted(names,key=lambda n:(key('CT1-order-v1',v['seed'],v['room'],v['start'],n),n))
        print('donors verified',counts,len(want),flush=True)
        entries=[dict(v,examined=inspected[v['seed']]) for v in f['entries']]
        for j,group in enumerate(pool.map(partial(verify_one,models=names),zip(entries,pr['raw'],strict=True)),1):
            complete.extend(group)
            if j%128==0:print('proof',j,flush=True)
    record=dict(rows=complete,status=counts,source=pin(R/'played.json'))
    print(stable(R/'proof.json.gz',record),len(complete),flush=True)
if __name__=='__main__':main()
