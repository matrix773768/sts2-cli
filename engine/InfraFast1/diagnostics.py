"""Small, fixed native profile and continuation samples. No capability-confirmation split is read."""
import gzip
import hashlib
import json
import os
import sys
import time

from fast1_paths import ARMS, ASSET, OUT, PANEL, RAW, REPO, save, sha
from guard import cpu


def read(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix=='.gz' else data)


def pinned(pin):
    path = ASSET/pin['path']
    assert sha(path)==pin['sha256']
    return path


def layers():
    from pipeline import Lane
    labels = read(REPO/'experiments/m1-infra-fast-0/meter-labels.json')
    meter = ASSET/'engine-builds/infra-fast-meter-v1/target/release/rep12c.exe'
    records = []
    for arm in ARMS:
        lane = Lane(arm,'original')
        lane.exe = meter
        try:
            for seed in PANEL[:4]:
                dest = RAW/f'native-meter-{arm}-{seed}.json'
                os.environ['FAST_METER'] = str(dest)
                row = lane.run(seed)
                expected = read(RAW/'acceptance'/arm/'original'/f'{seed}.json.gz')['summary']
                assert row['identity']==expected
                data = read(dest)
                assert len(data)>=len(labels) and not any(any(v) for v in data[len(labels):])
                records.append(dict(arm=arm,row=row,native=dict(zip(labels,data))))
        finally:
            os.environ.pop('FAST_METER',None)
            lane.close()
    save(OUT/'layers.json',dict(meter=sha(meter),units=['calls','exclusive_wall_ns','exclusive_thread_cpu_ns'],records=records))


def samples(name):
    if name=='12G':
        desc = read(REPO/'experiments/m1-rep-12g/labels-pilot.json')
        first = read(pinned(desc['index']))['assets'][0]
        rows = [r for r in read(pinned(first))['menus'] if r['label_valid']][:8]
        for r in rows:
            candidate = sorted(r['candidates'],key=lambda c:c['index'])[0]
            q = r['job']
            sample = int.from_bytes(hashlib.blake2b(repr((q['seed'],len(q['prefix']),'condition',0)).encode(),
                    digest_size=8,person=b'REP-12G').digest(),'little') & ((1<<63)-1)
            yield dict(q,one_step=False,search=False,open=True,detail=False,force=candidate['trace'],
                       paired_sample=sample),candidate['labels']['0']
    else:
        desc = read(REPO/'experiments/m1-rep-12h-night/r-pilot-noise.json')['pilot']
        first = read(pinned(desc['index']))['files'][0]
        for r in [r for r in read(pinned(first))['roots'] if r['valid']][:8]:
            s = r['outcomes']['reference']['0']
            yield dict(r['job'],one_step=False,detail=False,open=True,search=True,offline_pair=True,
                       transition_limit=32,force=r['reference']['actions'],paired_sample=s['sampler']),s


def conditional():
    from pipeline import p,selected,digest
    records = []
    for name,folder in [('12G','m1-rep-12g'),('12H','m1-rep-12h-night')]:
        exe = pinned(read(REPO/'experiments'/folder/'build.json')['executable'])
        pairs = list(samples(name))
        assert len(pairs)>=4
        sc,outer = p.value(),p.native.scorer()
        def score(q):
            ends = [o['end'] for o in q['c_menu']]
            return selected(sc.values(ends,q['deck']),ends)
        for rep in range(2):
            queries = [j for j,_ in pairs]
            if rep:
                queries.reverse()
            tick,used = time.perf_counter(),cpu()
            played = p.sim(queries,exe,outer,score)
            mid = time.perf_counter()
            checks = []
            for q,w in zip(queries,played,strict=True):
                f, = w['settled']
                tape = [a[1] for a in f['actions']]
                checks.append(dict(q,force=[],paired_audit=tape,search=False,offline_pair=False))
            proofs = p.sim(checks,exe)
            stop,spent = time.perf_counter(),cpu()
            restore = p.sim([dict(q,audit_root=True,measure_prefix=True,search=False,force=[],offline_pair=False,
                                  paired_sample=None) for q in queries],exe)
            witnesses = []
            for (q,saved),w,proof,replayed in zip(pairs[::-1] if rep else pairs,played,proofs,restore,strict=True):
                f, = w['settled']
                assert proof['status']=='verified'
                assert all(f[k]==proof[k] for k in ('hp','win','potions','entry','after','cs'))
                assert all(f[k]==saved[k] for k in ('hp','win','potions','entry','after'))
                tape = [a[1] for a in f['actions']]
                assert tape==saved.get('tape',saved.get('native')) and [a[2] for a in f['actions']]==proof['actions']
                if 'C_digest' in saved:
                    assert digest(f['cs'])==saved['C_digest']
                else:
                    assert f['cs']==saved['cs']
                witnesses.append(dict(seed=q['seed'],prefix=q['prefix'],sample=q['paired_sample'],trace=q['force'],
                                native=tape,hp=f['hp'],status='verified',restore_us=replayed['replay_us']))
            records.append(dict(name=name,rep=rep,exe=sha(exe),rows=witnesses,wall=stop-tick,
                                play=mid-tick,audit=stop-mid,cpu=spent-used))
    save(OUT/'conditional.json',records)


def transport():
    from pipeline import j
    rows = []
    for arm in ARMS:
        for seed in PANEL[:8]:
            w = read(RAW/'acceptance'/arm/'original'/f'{seed}.json.gz')
            echo = [q['c_menu'] for q,_ in w['input'] if 'c_menu' in q]
            full = w['menus']
            reduced = []
            for m in full:
                v = m.copy()
                if 'chosen' in m or 'score_only' in m:
                    v.pop('options')
                    v['fast1_echoed_options']=True
                reduced.append(v)
            data = [j.dumps(full),j.dumps(reduced)]
            times = [[],[]]
            for rep in range(6):
                for k in ([0,1] if rep%2==0 else [1,0]):
                    t = time.perf_counter_ns()
                    got = j.loads(data[k])
                    if k:
                        it = iter(echo)
                        for m in got:
                            if m.pop('fast1_echoed_options',False):
                                m['options'] = next(it)
                        assert next(it,None) is None
                    times[k].append(time.perf_counter_ns()-t)
                    assert got==full
                    del got
            rows.append(dict(arm=arm,seed=seed,bytes=list(map(len,data)),decode_ns=times))
    save(OUT/'transport-micro.json',rows)


if __name__=='__main__':
    {'layers':layers,'conditional':conditional,'transport':transport}[sys.argv[1]]()
