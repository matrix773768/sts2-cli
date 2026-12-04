"""Policy-observation IPC and native replay shared by R, F and V."""

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from contract import ASSET, CONFIRM, EXE, OUT, RAW, REPO, SPLITS, WORKERS, bindings, read, verify_seed, write
import night_host
sys.modules['host']=night_host
from fv_runtime import p
from fv_score import choose

p.native.LOG=p.wire.LOG=RAW
p.worlds.SPLITS=SPLITS
p.worlds.DATA=RAW/'entry-sources'


def salt(*parts):
    return int.from_bytes(hashlib.blake2b(repr(parts).encode(),digest_size=8,person=b'REP12H').digest(),'little') & ((1<<63)-1)


def chunks(rows,n):
    return [rows[i:i+n] for i in range(0,len(rows),n)]


def parallel(fn,units,workers=WORKERS,end=CONFIRM):
    def check(x):
        if time.time()>=end-15:raise RuntimeError('Next shard would cross phase limit')
        return fn(x)
    if not units:return []
    with ThreadPoolExecutor(min(workers,len(units))) as pool:
        return list(pool.map(check,units))


def roots(split,count):
    first,maximum=SPLITS[split]
    assert count%8==0 and 0<count<=maximum
    RAW.mkdir(parents=True,exist_ok=True)
    p.worlds.baseline(split,count)
    paths=[x for x in sorted((p.worlds.DATA/'greedy'/split).glob('*.json.gz')) if first<=int(x.name.split('.')[0])<first+count]
    source=[w for path in paths for w in read(path)]
    assert sorted(w['world'] for w in source)==list(range(first,first+count))
    jobs=p.worlds.roots(split,count)
    for q,_ in jobs:verify_seed(split,q['seed'])
    write(OUT/f'entry-{split}-{count}.json',dict(split=split,count=count,fights=len(jobs),
         status=dict(Counter(w['status'] for w in source)),sources=[bindings(x) for x in paths]))
    return jobs


def exchange(jobs,exe,outer,score):
    """Same collector envelopes with a structured optional reveal response."""
    with tempfile.TemporaryDirectory(dir=RAW) as folder:
        work=type(RAW)(folder)
        for n in ('capacity.bin','capacity.json'):shutil.copyfile(p.native.W/n,work/n)
        (work/'jobs.json').write_bytes(p.orjson.dumps(jobs))
        with (work/'stderr').open('wb') as er, subprocess.Popen(
            [exe,'collect',REPO/'experiments',work],cwd=REPO,env=dict(os.environ,REP6B_OUTSIDE=str(p.native.OUTSIDE)),
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=er,creationflags=subprocess.CREATE_NO_WINDOW) as worker:
            try:
                for line in worker.stdout:
                    if not line.startswith(b'{'):continue
                    q=p.orjson.loads(line)
                    reply=score(q) if 'c_menu' in q else outer(q)
                    worker.stdin.write(p.orjson.dumps(reply)+b'\n')
                    worker.stdin.flush()
                if worker.wait():
                    failure=RAW/'failures'/f'ipc-{time.time_ns()}.json'
                    write(failure,dict(inputs=jobs,stderr=(work/'stderr').read_text(errors='replace')[-12000:]))
                    raise RuntimeError(failure)
            finally:
                if worker.poll() is None:worker.kill();worker.wait()
        return p.orjson.loads((work/'episodes.json').read_bytes())


class Runtime:
    def __init__(self,value_pin=None,r_model=None,r_threshold=None):
        from contract import freeze
        self.contract=freeze()
        self.assets=self.contract['assets']
        self.base=p.value()
        self.outer=p.native.scorer()
        self.random=r_model
        self.threshold=r_threshold
        if value_pin:
            import torch
            from contract import sha
            weight=ASSET/value_pin['path']
            assert sha(weight)==value_pin['sha256']
            self.base.model.load_state_dict(torch.load(weight,map_location='cpu',weights_only=False)['model'])

    def run(self,arm,jobs,*,collect=False):
        if arm=='U':
            return p.sim([dict(q,search=False,open=True) for q in jobs],ASSET/self.assets['greedy']['path'])
        cap=int(arm[1:]) if arm in ('O64','O96') else 32
        source=EXE if arm in ('R','survey','pairA','pairO64','pairU','next') else ASSET/self.assets['open']['path']
        if arm in ('O64','O96'):source=ASSET/self.contract['native_future']['executable']['path']
        if arm=='pairO64':cap=64
        observations=[]
        def score(q):
            begin=time.perf_counter_ns()
            ends=[x['end'] for x in q['c_menu']]
            values=self.base.values(ends,q['deck'])
            best=choose(values,ends)
            old_done=time.perf_counter_ns()
            sent=best
            meta=dict(choice=best,values=values,old_ns=old_done-begin)
            if arm=='R' and q.get('random') and not q.get('score_only'):
                assert self.random is not None
                predictions,features_ns,forward_ns=self.random(q,best,values[best])
                meta.update(predictions=predictions,feature_ns=features_ns,r_forward_ns=forward_ns)
                take=max(range(len(predictions)),key=predictions.__getitem__)
                if predictions[take]>self.threshold:
                    picked=q['random'][take]
                    index=picked['action']
                    sent=dict(deterministic=best,reveal=index)
                    meta['reveal']=index
                    meta['reveal_witness']=dict(action=picked,deterministic=q['c_menu'][best],
                                                estimated_hp_gap=predictions[take])
            if collect:meta['query']=q
            observations.append(meta)
            return sent
        search=arm not in ('pairU','next')
        inputs=[dict(q,open=True,search=search,transition_limit=cap,reveal=arm=='R',
                     survey=arm=='survey',offline_pair=arm in ('pairA','pairO64'),next_c=arm=='next') for q in jobs]
        result=exchange(inputs,source,self.outer,score if search else None)
        items=iter(observations)
        for w in result:
            for m in w.get('search_log',[]):
                if not any(k in m for k in ('chosen','score_only','revealed')):continue
                meta=next(items)
                assert m.get('chosen',m.get('score_only',m.get('deterministic')))==meta['choice']
                assert m.get('revealed')==meta.get('reveal')
                m['night_score']=meta
        assert next(items,None) is None
        return result

    def audit(self,jobs,worlds,paired=False):
        if paired:
            inputs=[dict(q,paired_audit=actions(w),search=False,detail=False,force=[],one_step=False,
                         next_c=False,reveal=False,survey=False)
                    for q,w in zip(jobs,worlds,strict=True)]
            return p.sim(inputs,EXE)
        author=ASSET/self.assets['greedy']['path']
        inputs=[dict(q,force=actions(w),search=False,open=True,detail=False,one_step=False)
                for q,w in zip(jobs,worlds,strict=True)]
        return p.sim(inputs,author)


def actions(w):
    fight,=w['settled']
    return [r[1] for r in fight['actions']]


def check_real(first,other):
    a,=first['settled'];b,=other['settled']
    assert a==b
    for m in first['search_log']:
        if 'revealed' in m:
            assert a['actions'][m['step']][1]==m['revealed']
        if 'chosen' in m:
            opt=m['options'][m['chosen']]
            last=m['step']+len(opt['actions'])
            assert [r[1] for r in a['actions'][m['step']:last]]==opt['actions']
            if opt['end'].get('terminal'):
                assert a['hp']==opt['end']['hp'] and last==len(a['actions'])
            else:
                assert [last-1,opt['end']] in a['cs']
    return a


def search_cost(world):
    total=Counter()
    for m in world['search_log']:
        s=m['stats'];chunk=m.get('night_score',{})
        total.update(queries=1,simulations=s['steps'],choices=m['count'],reference=m['has_reference'],
                     generated_ns=m['generation_ns'],value_ns=chunk.get('old_ns',0),
                     reveals=int('revealed' in m),r_encode_ns=chunk.get('feature_ns',0),
                     r_forward_ns=chunk.get('r_forward_ns',0))
        scan=m.get('reveal_scan') or {}
        if scan:
            total.update(random_legal=scan['eligible'],random_scan=scan['tried'],random_capped=scan['capped'],
                         random_draw=scan['status'].get('unknown_draw',0),random_rng=scan['status'].get('unknown_rng',0))
        if 'revealed' in m:
            assert m['has_reference']
    return total
