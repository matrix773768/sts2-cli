"""Lock a recoverable overnight candidate before running any new-world inference."""
import gzip
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
FW2 = HERE.parent / 'm1-core-fw2'
sys.path.insert(0, str(FW2))
import torch
from train import WORLD, Policy, Runner, digest, job, save_gz, summary
from compare import paired

NIGHT = WORLD / 'fw2-work/night-B'
BASE = FW2 / 'evidence/decisions-5037164.pt'
SCRATCH = WORLD / 'fw3-work'
PANELS = {'greedy': (81000000, 1024), 'stochastic': (82000000, 512)}
ENGINE = WORLD / 'fw1-build/target/release/fw1.exe'


def write(name, obj):
    (HERE / name).write_text(json.dumps(obj, indent=1, allow_nan=False) + '\n', encoding='utf8')


def main():
    torch.set_num_threads(1)
    options = []
    for path in sorted(NIGHT.glob('*.pt')):
        cp = torch.load(path, weights_only=False, map_location='cpu')
        s = cp['state']
        ev = s['evals'][-1]
        assert ev['decisions'] == s['total'] and s['update'] == ev['update']
        options.append((ev['status'].get('Victory', 0), *ev['reach'][1:][::-1],
                        ev['mean_floor'], path.name, digest(path), s['total']))
    candidate = max(options)
    protocol = dict(rank=['wins', 'act3', 'act2', 'mean_floor'], options=options,
                    candidate=candidate[4], candidate_sha=candidate[5], baseline_sha=digest(BASE),
                    panels=PANELS, policy_rng='200000000 + pair index', engine=digest(ENGINE))
    if (HERE / 'selection.json').exists():
        assert json.loads((HERE / 'selection.json').read_text()) == json.loads(json.dumps(protocol))
    else:
        write('selection.json', protocol)
    all_rows = {}
    receipts = {}
    for arm, path in [('FW2', BASE), ('FW3', NIGHT / candidate[4])]:
        cp = torch.load(path, weights_only=False, map_location='cpu')
        assert cp['exe'] == protocol['engine']
        net = Policy()
        net.load_state_dict(cp['model'])
        runner = Runner(ENGINE, SCRATCH / arm, 3)
        net.export(runner.weights)
        assert digest(runner.weights) == cp['state']['evals'][-1]['weights']
        for mode, (first, n) in PANELS.items():
            destination = HERE / f'paired-{arm}-{mode}.json.gz'
            rows = []
            start = time.perf_counter()
            before = runner.worker_s
            for offset in range(0, n, 32):
                batch, _ = runner.collect([job(first+i, 200000000+i, mode=mode)
                                           for i in range(offset, min(n, offset+32))])
                rows.extend(batch)
            assert [r['seed'] for r in rows] == list(range(first, first+n))
            assert all(r['task']=='A' and not r['prefix_len'] for r in rows)
            # Preserve complete actions, endpoints and all other engine observations.
            save_gz(destination, rows)
            receipts[f'{arm}-{mode}'] = dict(weights=digest(runner.weights), sha256=digest(destination),
                 wall_s=time.perf_counter()-start, worker_s=runner.worker_s-before, **summary(rows))
            # Paired inference only needs the status, act, floor and seed.
            all_rows[arm, mode] = [{k:r[k] for k in ('status','seed','act','floor') if k in r} for r in rows]
            print(arm, mode, receipts[f'{arm}-{mode}']['status'],flush=True)
    effects = {m:paired(all_rows['FW2',m], all_rows['FW3',m]) for m in PANELS}
    write('confirmation.json', dict(receipts=receipts, paired_FW3_minus_FW2=effects,
                                    method='paired percentile bootstrap, 4000 resamples, seed 39041'))


if __name__ == '__main__':
    main()
