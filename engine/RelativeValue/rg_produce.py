"""Preselect public A32 menus, execute U5313 suffixes, and audit the actual tape."""

import itertools
import hashlib
import sys
import time
from collections import Counter
from statistics import mean

import numpy as np

from rg_contract import ASSET, OUT, RAW, bindings, freeze, read, seal, write
from rg_runtime import batches, native, parallel, root_entries, seed_for
from rg_runtime import p
from fv_score import Scorer, choose
from host import cpu_seconds


class MenuScorer(Scorer):
    def scores(self, query, arms):
        if tuple(arms)==('Z',):
            old,cost=super().scores(query,('A',))
            return {'Z':old['A']},cost
        return super().scores(query,arms)


def job_roots(entries):
    for q,fight in entries:
        tape=[row[1] for row in fight['actions']]
        if not tape:continue
        base=seed_for(q['seed'],len(q['prefix']),'location')
        # One battle entry and one ordinary later physical opportunity.
        for offset in sorted({0,min(len(tape)-1,2+base % 9)}):
            yield dict(q,prefix=q['prefix']+tape[:offset],one_step=True,detail=False)


def effect_profile(packet):
    if not packet:return {}
    features={}
    for group in packet['groups']:
        card=group['card']
        key=(card['kind'],card['level'],card['cost'])
        rows=[]
        for branch in group['actions']:
            e=branch['effect']
            if e is not None:
                rows.append(tuple((r['slot'],r['hp'],r['block'],r['alive_change'],tuple(map(tuple,r['powers'])))
                                  for r in e['enemies']))
        features[key]=(group['prob'],group['top'],tuple(rows))
    return features


def select_menu(q,m):
    if 'predictions' not in m:
        return dict(status='single_C' if m['options'] else 'no_C',available=len(m['options']))
    source=m['predictions']['query']
    options=m['options']
    features=source['future_packets']
    old=m['predictions']['values']['Z']
    selected=choose(old,[r['end'] for r in options])
    ref=next((i for i,r in enumerate(options) if r['reference']),None)
    rng=np.random.default_rng(seed_for(q['seed'],len(q['prefix']),'candidate_slot'))
    random_slot=(int(rng.integers(3))==0)
    kept={selected:'A'}
    if ref is not None and ref not in kept:
        kept[ref]='reference'
    first=effect_profile(features[selected])
    def compare(i):
        p=effect_profile(features[i])
        contrast=sum(first.get(k)!=p.get(k) for k in first.keys()|p.keys())
        return (options[i]['end']==options[selected]['end'], -min(contrast,4), abs(old[selected]-old[i]),i)
    alternating=sorted((i for i in range(len(options)) if i not in kept),key=compare)
    if alternating:
        pool=[i for i in alternating if effect_profile(features[i])!=first] or alternating
        i=min(pool,key=lambda j:(options[j]['end']==options[selected]['end'],abs(old[selected]-old[j]),j))
        kept[i]='near_mechanism_alternative'
        alternating.remove(i)
    if alternating and random_slot:
        j=alternating.pop(int(rng.integers(len(alternating))))
        kept[j]='random'
    for i in alternating:
        if len(kept)>=4:break
        kept[i]='mechanism_alternative'
    assert 2<=len(kept)<=4
    candidates=[dict(index=i,reason=kind,trace=options[i]['actions'],board=options[i]['end'],
                    packet=features[i],old=old[i],reference=options[i]['reference']) for i,kind in kept.items()]
    assert len({tuple(c['trace']) for c in candidates})==len(candidates)
    return dict(status='eligible',available=len(options),deployable=m['has_reference'],reference=ref,
                first=selected,deck=source['deck'],candidates=candidates)


def generate(split,count):
    entries=root_entries(split,count)
    roots=list(job_roots(entries))
    sc=MenuScorer()
    root=RAW/'menus'/split
    shards=list(enumerate(batches(roots,24)))

    def generate_one(item):
        i, queries = item
        path=root/f'{i:04}.json.gz'
        if path.exists():
            obj=read(path)
            assert [r['job'] for r in obj]==queries
            return bindings(path)
        scored=sc.run('Z',queries,collect=True)
        frozen=sc.run('A',queries)
        records=[]
        for q,a,c in zip(queries,frozen,scored,strict=True):
            ma,=a['search_log']
            mc,=c['search_log']
            assert all(ma[k]==mc[k] for k in ('options','has_reference','stats','prefixes'))
            if 'predictions' in ma:
                assert ma['predictions']['values']['A']==mc['predictions']['values']['Z']
            records.append(dict(select_menu(q,mc),job=q,menu_steps=mc['stats']['steps']))
        write(path,records)
        if i%20==0:print(split,'menu block',i,'/',len(shards),flush=True)
        return bindings(path)

    assets=parallel(generate_one,shards)
    counts=Counter(r['status'] for pin in assets for r in read(ASSET/pin['path']))
    return seal(f'menus-{split}-{count}.json',dict(split=split,worlds=count,roots=len(roots),counts=dict(counts),assets=assets))


def safe_native(jobs,exe, errors):
    try:
        return native(jobs,exe)
    except (RuntimeError, AssertionError) as exc:
        if len(jobs)==1:
            errors.append(dict(job=jobs[0],error=str(exc)))
            return [dict(status='native_worker_error')]
        mid=len(jobs)//2
        return safe_native(jobs[:mid],exe,errors)+safe_native(jobs[mid:],exe,errors)


def realized(world,route):
    if len(world.get('settled',[]))!=1:
        return dict(status=world['status'])
    f=world['settled'][0]
    tape=[a[1] for a in f['actions']]
    if tape[:len(route['trace'])]!=route['trace']:
        return dict(status='forced_prefix_mismatch',actions=tape)
    endpoint=route['board']
    if endpoint.get('terminal'):
        matches=len(tape)==len(route['trace']) and f['hp']==endpoint['hp']
    else:
        matches=[len(route['trace'])-1,endpoint] in f['cs']
    return dict(status='verify' if matches else 'C_mismatch',hp=f['hp'],win=f['win'],
                potions=f['potions'],after=f['after'],native=tape,cs=f['cs'],action_names=[a[2] for a in f['actions']],
                fingerprint=world['hash'],entry=f['entry'])


def label_blocks(data,use_primary,use_recheck,limit,mode='sampled'):
    partition=data['split']
    sc=Scorer()
    fixed=ASSET/sc.frozen['greedy']['path']
    from rg_contract import EXE
    final=RAW/'labels'/partition/f'{mode}-{use_primary}-{use_recheck}'
    meter=time.perf_counter();cpu=cpu_seconds()
    cooked=[]
    counts=Counter()
    fingerprint=[]
    for asset in data['assets']:
        fingerprint.append(asset['sha256'])
        cooked.extend(r for r in read(ASSET/asset['path']) if r['status']=='eligible')
    def do_group(group):
        i, records=group
        local_errors=[]
        path=final/f'{i:04}.json.gz'
        if path.exists():
            result=read(path)
            assert result['menu_pins']==fingerprint and [r['job'] for r in result['menus']]==[r['job'] for r in records]
            return result['counts'],len(result['menus']),sum(r['label_valid'] for r in result['menus']),bindings(path)
        records=[dict(r,candidates=[dict(c) for c in r['candidates']]) for r in records]
        original=[]
        sampled=[]
        for m,root in enumerate(records):
            q=dict(root['job'],one_step=False,search=False,open=True,detail=False)
            for c,candidate in enumerate(root['candidates']):
                request=dict(q,force=candidate['trace'])
                original.append((m,c,'original',request))
                for j in range(use_primary+use_recheck):
                    k=seed_for(q['seed'],len(q['prefix']),'condition',j)
                    sampled.append((m,c,str(j),dict(request,paired_sample=k)))
        attempted=Counter()
        for work,engine in ((original,fixed),(sampled,EXE)):
            if not work:continue
            simulation=[]
            for chunk in batches(work,96):
                simulation.extend(safe_native([r[3] for r in chunk],engine,local_errors))
            verifying=[]
            mapped=[]
            for (m,c,w,q),world in zip(work,simulation,strict=True):
                candidate=records[m]['candidates'][c]
                result=realized(world,candidate)
                mapped.append((m,c,w,result))
                if result['status']=='verify':
                    verifying.append(dict(q,force=[],paired_audit=result['native']))
            proof=iter([x for chunk in batches(verifying,96) for x in safe_native(chunk,EXE,local_errors)])
            for m,c,w,out in mapped:
                if out['status']=='verify':
                    audit=next(proof)
                    same=(audit.get('status')=='verified' and all(out[k]==audit[k] for k in ('hp','win','potions','after','cs','entry'))
                          and out['action_names']==audit['actions'])
                    out['status']='verified' if same else 'independent_audit_mismatch'
                    if same:
                        out['C_steps']=[x[0] for x in out['cs']]
                        out['C_digest']=hashlib.sha256(p.orjson.dumps(out.pop('cs'),option=p.orjson.OPT_SORT_KEYS)).hexdigest()
                    else:
                        out['audit']=audit
                attempted[out['status']]+=1
                records[m]['candidates'][c].setdefault('labels',{})[w]=out
            assert next(proof,None) is None
        for root in records:
            active=[str(j) for j in range(use_primary)] if use_primary else ['original']
            required=set(active)|{'original'}
            root['label_valid']=all(c['labels'][w]['status']=='verified' for w in required for c in root['candidates'])
            if root['label_valid']:
                for c in root['candidates']:c['target']=mean(c['labels'][w]['hp'] for w in active)
        data=dict(menus=records,counts=dict(attempted),failures=local_errors,menu_pins=fingerprint)
        write(path,data)
        if i%12==0:print(partition,'label block',i,dict(attempted),flush=True)
        return data['counts'],len(records),sum(r['label_valid'] for r in records),bindings(path)

    manifests=[]
    verified=0
    tried=0
    # Bounded waves allow a deterministic cap by the original public root order.
    waves=batches(list(enumerate(batches(cooked,16))),12)
    for wave in waves:
        if verified>=limit:break
        for counts_block, rows_block, valid_block, pin in parallel(do_group,wave,12):
            manifests.append(pin)
            counts.update(counts_block)
            tried+=rows_block
            verified+=valid_block
    index=RAW/'indices'/f'{partition}-{mode}-{use_primary}-{use_recheck}.json'
    write(index,dict(assets=manifests,limit=limit,valid=verified,primary=use_primary,repeat=use_recheck,
                     tried=tried,split=partition,counts=dict(counts),mode=mode))
    result=dict(index=bindings(index),limit=limit,labeled=min(limit,verified),verified=verified,tried=tried,
                primary=use_primary,repeat=use_recheck,counts=dict(counts),mode=mode,
                wall=time.perf_counter()-meter,cpu=cpu_seconds()-cpu)
    write(OUT/f'labels-{partition}.json',result)
    return result


def load_menus(split,compact=False):
    record=read(OUT/f'labels-{split}.json')
    index=read(ASSET/record['index']['path'])
    rows=[]
    for entry in index['assets']:
        for r in read(ASSET/entry['path'])['menus']:
            if not r['label_valid']:continue
            r['candidates'].sort(key=lambda c:c['index'])
            if compact:
                for c in r['candidates']:c.pop('labels')
            rows.append(r)
            if len(rows)==index['limit']:return rows
    return rows[:index['limit']]


def diagnose_variance():
    records=load_menus('pilot')
    blocks={1:[],4:[],8:[]}
    pairs=0
    paired_var=[]
    independent_var=[]
    for root in records:
        labels=[row['labels'] for row in root['candidates']]
        if any(row[str(i)]['status']!='verified' for row in labels for i in range(16)):continue
        hp=np.array([[lab[str(i)]['hp'] for i in range(16)] for lab in labels])
        for i,j in itertools.combinations(range(len(labels)),2):
            v=hp[i]-hp[j]
            paired_var.append(v.var(ddof=1))
            independent_var.append(hp[i].var(ddof=1)+hp[j].var(ddof=1))
            compare=float(v[8:].mean())
            for k in blocks:
                active=float(v[:k].mean())
                blocks[k].append([active,compare,float(v[:k].var(ddof=1)) if k>1 else 0])
            pairs+=1
    assert pairs
    summary={}
    for k,data in blocks.items():
        pred,reference,var=np.asarray(data).T
        active=(pred!=0)&(reference!=0)
        summary[k]=dict(pair_count=pairs,rmse=float(np.mean((pred-reference)**2)**.5),
                        mean_within_pair_variance=float(var.mean()) if k>1 else None,
                        sign_agree=float(np.mean(pred[active]*reference[active]>0)) if active.any() else None,
                        both_nonzero=int(active.sum()))
    result=dict(roots=len(records),summary=summary,mean_paired_variance=float(np.mean(paired_var)),
        mean_nominal_independent_variance=float(np.mean(independent_var)),
        primary=8 if summary[8]['rmse'] <= .85*summary[4]['rmse'] else 4,
        contract='common first k compared with disjoint eight worlds; choose 8 only with at least 15% further RMSE reduction')
    seal('pilot-noise.json',result)
    return result


def conditional_gate():
    from rg_contract import EXE
    roots=load_menus('pilot')
    assert len(roots)>=24
    jobs=[]
    evidence=[]
    for r in roots[:36]:
        for c in r['candidates']:
            q=dict(r['job'],one_step=False,search=False,open=True,detail=False,force=c['trace'])
            seed=seed_for(q['seed'],len(q['prefix']),'condition',0)
            jobs.append(dict(q,paired_sample=seed,paired_scramble_first=seed_for(seed,'different-prior')))
            evidence.append((r,c))
    output=[w for part in parallel(lambda jobs:native(jobs,EXE),batches(jobs,24)) for w in part]
    keys=('hp','win','potions','after','native','action_names','fingerprint','entry')
    witness=[]
    for (r,c),world in zip(evidence,output,strict=True):
        actual=realized(world,c)
        saved=c['labels']['0']
        assert saved['status']=='verified' and actual['status']=='verify'
        assert all(actual[k]==saved[k] for k in keys),(r['job']['seed'],c['trace'])
        if 'C_digest' in saved:
            assert hashlib.sha256(p.orjson.dumps(actual['cs'],option=p.orjson.OPT_SORT_KEYS)).hexdigest()==saved['C_digest']
        else:
            assert actual['cs']==saved['cs']
        witness.append(dict(seed=r['job']['seed'],prefix=r['job']['prefix'],trace=c['trace'],
                            hp=saved['hp'],tape=saved['native']))
    varied=sum(len({c['labels'][str(k)]['hp'] for k in range(8)})>1 for _,c in evidence)
    assert varied>0
    file=RAW/'conditional-gate-tapes.json.gz'
    write(file,witness)
    seal('conditional-gate.json',dict(passed=True,roots=min(36,len(roots)),verified=len(evidence),varied=varied,
        perturbation='resample a different private incoming pile and streams before the same designated sample',
        proof=bindings(file)))


def original_calibration():
    from fv_panel import clustered
    records=load_menus('pilot')
    worlds=[]
    differences=[]
    rmse=[]
    apparent=[]
    candidate_counter=0
    for root in records:
        rows=root['candidates']
        actual=np.array([c['labels']['original']['hp'] for c in rows])
        synthetic=np.array([c['target'] for c in rows])
        observed_error=synthetic-actual
        worlds.append(root['job']['seed'])
        differences.append(float(observed_error.mean()))
        rmse.extend(observed_error.tolist())
        candidate_counter+=len(actual)
        apparent.extend((observed_error[:,None]-observed_error)[np.triu_indices(len(rows),1)].tolist())
    result=dict(worlds=len(set(worlds)),roots=len(records),candidates=candidate_counter,
        HP_shift=clustered(worlds,differences),candidate_rmse=float(np.mean(np.square(rmse))**.5),
        gap_rmse=float(np.mean(np.square(apparent))**.5),
        scope='Untouched physical world versus the eight-world label. Diagnostic; one original continuation per candidate.')
    seal('original-calibration.json',result)


def training_preview():
    k=read(OUT/'pilot-noise.json')['primary']
    folder=RAW/'labels'/'train'/f'sampled-{k}-0'
    assets=[]
    valid=0
    tried=0
    counts=Counter()
    while valid<512:
        p=folder/f'{len(assets):04}.json.gz'
        if not p.exists():raise RuntimeError('First 512 verified training menus have not arrived')
        block=read(p)
        assets.append(bindings(p))
        counts.update(block['counts'])
        tried+=len(block['menus'])
        valid+=sum(r['label_valid'] for r in block['menus'])
    index=RAW/'indices'/'training-preview.json'
    write(index,dict(assets=assets,limit=512,valid=valid,primary=k,repeat=0,tried=tried,
                     split='train',counts=dict(counts),mode='sampled'))
    seal('labels-preview.json',dict(index=bindings(index),labeled=512,tried=tried,primary=k,
                                  source='First 512 successful training roots, nested in the eventual main inventory.'))


def root_snapshots(split):
    roots=load_menus(split,compact=True)
    by=read(OUT/f'labels-{split}.json')['index']
    sc=Scorer()
    engine=ASSET/sc.frozen['greedy']['path']

    def batch(item):
        i,group=item
        path=RAW/'public-roots'/split/f'{i:04}.json.gz'
        if path.exists():
            assert read(path)['source']==by
            return bindings(path)
        js=[dict(r['job'],detail=True,one_step=True,open=True,search=False) for r in group]
        data=native(js,engine)
        rows=[]
        for q,w,r in zip(js,data,group,strict=True):
            assert w['steps']==1 and w['world']==q['seed']
            root,=(row for row in w['rows'] if 'physical' in row and 'board' in row)
            rows.append(dict(seed=q['seed'],prefix=q['prefix'],entry=r['job']['enc'],
                             room=q['room'],deck=r['deck'],board=root['board'],actor_menu=root['menu'],
                             slot_binding=root['physical'],reference=r['reference'],
                             routes=[c['trace'] for c in r['candidates']]))
        write(path,dict(source=by,rows=rows))
        return bindings(path)

    pins=parallel(batch,list(enumerate(batches(roots,64))),12)
    seal(f'public-roots-{split}.json',dict(source=by,roots=len(roots),assets=pins))


def main():
    split=sys.argv[1]
    if split=='variance':
        print(diagnose_variance());return
    if split=='gate':
        conditional_gate();return
    if split=='original':
        original_calibration();return
    if split=='preview':
        training_preview();return
    if split=='snapshots':
        root_snapshots(sys.argv[2]);return
    assert split in ('pilot','train','dev','confirm')
    freeze()
    count=int(sys.argv[2]);n=int(sys.argv[3])
    menus=generate(split,count)
    if split=='pilot':
        print(label_blocks(menus,8,8,n),flush=True)
    else:
        k=read(OUT/'pilot-noise.json')['primary']
        print(label_blocks(menus,k,k if split=='confirm' else 0,n),flush=True)


if __name__=='__main__':
    main()
