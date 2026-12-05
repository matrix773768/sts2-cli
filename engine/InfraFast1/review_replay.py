"""Reconstruct seven H2 scenes in the original physical worlds; use only frozen policies."""
import gzip
import json
import sys

from fast1_paths import HERE, OUT, RAW, REPO, save, sha
from failure_review import index

sys.path.insert(0,str(HERE.parent/'NightValue'))
import h_runtime as h
from reveal_fit import load_predictor

SCENES=[('R4096',4294200018,4,0),('R4096',4294200065,7,18),('R4096',4294200021,16,5),
        ('R4096',4294200021,16,6),('V65536',4294200060,16,0),
        ('R4096',4294200040,16,2),('V65536',4294200040,16,24)]
BOOK=RAW/'public-review'
h.RAW=h.p.native.LOG=h.p.wire.LOG=BOOK
BOOK.mkdir(parents=True,exist_ok=True)


def dump(path,value):
    path.write_bytes(gzip.compress(h.p.orjson.dumps(value),1,mtime=0))


def settlement(w):
    f,=w['settled']
    return dict(hp=f['hp'],win=f['win'],potions=f['potions'],actions=[v[1] for v in f['actions']])


def play(rt,arm,q):
    result,=rt.run(arm,[dict(q,witness=True)],collect=True)
    proof,=rt.audit([dict(q,witness=False)],[result])
    h.check_real(result,proof)
    assert len(result['rows'])==len(result['settled'][0]['actions'])
    for row,act in zip(result['rows'],result['settled'][0]['actions'],strict=True):
        assert row['native']==act[1] and row['full_menu'][act[1]]==act[2]
    return result


def governing(w,step):
    for m in reversed(w['search_log']):
        if m['step']>step:
            continue
        if 'revealed' in m and step==m['step']:
            return m
        if 'chosen' in m and step<m['step']+len(m['options'][m['chosen']]['actions']):
            return m
        if m['step']==step:
            return m
    raise ValueError(f'No governing query at {step}')


def make():
    # Historical Windows checkout hashed CRLF for this one Markdown ledger.
    # Verify that byte representation without rewriting the checkout or frozen protocol.
    import contract
    import hashlib
    historical=REPO/'experiments/m1-rep-12d/architecture-audit.md'
    original_sha=contract.sha
    def windows_ledger_sha(path):
        if path==historical:
            data=path.read_bytes().replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')
            return hashlib.sha256(data).hexdigest()
        return original_sha(path)
    contract.sha=windows_ledger_sha
    pins=json.loads((REPO/'experiments/m1-rep-12h-night/battle-h2.json').read_bytes())['identities']
    rt=h.Runtime()
    rtR=h.Runtime(r_model=load_predictor(pins['R4096']['weight']),r_threshold=pins['R4096']['threshold'])
    rtV=h.Runtime(value_pin=pins['V65536']['weight'])
    archives={arm:index(arm) for arm in ['A','R4096','V65536']}
    whole={}
    summary=[]
    for arm,seed,floor,step in SCENES:
        key,= [k for k,(v,_) in archives[arm].items() if k[0]==seed and v['floor']==floor]
        src,src_idx=archives[arm][key]
        q=h.p.full(seed,task='C',prefix=src['prefix'],floor=floor,act=1,enc=src['enc'],room=src['room'],
                   boss=int(src['room']=='Boss'),pct=0,measure_prefix=True)
        policy,inner=(rtR,'R') if arm=='R4096' else (rtV,'A')
        for name,r,kind in [('A',rt,'A'),(arm,policy,inner)]:
            if (key,name) not in whole:
                w=play(r,kind,q)
                old=archives[name][key][0]
                assert all(old[k]==v for k,v in settlement(w).items()),(name,key)
                whole[key,name]=w
        original=whole[key,'A']
        actual=whole[key,arm]
        actions=settlement(actual)['actions']
        shared=actions[:step]==settlement(original)['actions'][:step]
        root=dict(q,prefix=q['prefix']+actions[:step])
        replay_a=play(rt,'A',root)
        replay_mod=play(policy,inner,root)
        board=actual['rows'][step]['board']
        assert board==replay_a['rows'][0]['board']==replay_mod['rows'][0]['board']
        assert actual['rows'][step]['full_menu']==replay_a['rows'][0]['full_menu']==replay_mod['rows'][0]['full_menu']
        base_world,base_step=(original,step) if shared else (replay_a,0)
        base_query=governing(base_world,base_step)
        deployed=governing(actual,step)
        doc=dict(arm=arm,seed=seed,floor=floor,step=step,entry=key[1],source=src_idx,job=q,root=root,
                 shared=shared,original_hp=settlement(original),module_hp=settlement(actual),
                 base_world=base_world,base_step=base_step,module_world=actual,base_query=base_query,
                 module_query=deployed,root_a=replay_a,root_module=replay_mod)
        if arm=='R4096':
            assert deployed['step']==step and deployed['revealed']==actions[step]
            hybrid=play(rt,'A',dict(root,prefix=root['prefix']+[actions[step]]))
            joined=actions[:step+1]+settlement(hybrid)['actions']
            proof,=rt.audit([q],[dict(settled=[dict(actions=list(enumerate(joined)))])])
            joint=settlement(proof)
            assert joint['actions']==joined and joint['hp']==settlement(hybrid)['hp']
            doc.update(hybrid=hybrid,hybrid_full=joint)
        else:
            # Rank the *same ordered candidates*. At a committed step the archived selection was made earlier.
            matrices=[]
            for label,m,at in [('deployed',deployed,deployed['step']),('at_scene',replay_mod['search_log'][0],step)]:
                if label=='at_scene' and at==deployed['step']:
                    continue
                opts=m['options']
                query=m['night_score']['query']
                ends=[o['end'] for o in opts]
                old=rt.base.values(ends,query['deck'])
                new=rtV.base.values(ends,query['deck'])
                assert new==m['night_score']['values']
                job=dict(q,prefix=q['prefix']+actions[:at],open=True,search=False,witness=True)
                witnesses=h.p.sim([dict(job,force=o['actions']) for o in opts],
                                   h.ASSET/rt.assets['greedy']['path'])
                paths=[]
                for o,w in zip(opts,witnesses,strict=True):
                    seq=w['settled'][0]['actions'][:len(o['actions'])]
                    assert [a[1] for a in seq]==o['actions']
                    f=w['settled'][0]
                    if o['end'].get('terminal'):
                        assert len(seq)==len(f['actions']) and o['end']['hp']==f['hp']
                    else:
                        assert [len(seq)-1,o['end']] in f['cs']
                    paths.append([dict(action=a[2],board=row['board'],native=a[1])
                                  for a,row in zip(seq,w['rows'])])
                matrices.append(dict(label=label,origin=at,old=old,new=new,options=opts,paths=paths,
                                     old_best=h.choose(old,ends),new_best=h.choose(new,ends)))
            doc['matrices']=matrices
        name=f'{arm}-{seed}-{step}.json.gz'
        dump(BOOK/name,doc)
        summary.append(dict(arm=arm,seed=seed,step=step,shared=shared,origin=deployed['step'],
            old=settlement(original)['hp'],actual=settlement(actual)['hp'],
            hybrid=doc.get('hybrid_full',{}).get('hp'),file=name,sha256=sha(BOOK/name)))
        print(summary[-1],flush=True)
    save(OUT/'physical-review-index.json',dict(scenes=summary,weights=pins,original_physical_only=True))


if __name__=='__main__':
    make()
