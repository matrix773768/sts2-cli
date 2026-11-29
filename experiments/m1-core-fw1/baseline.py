"""Frozen paired opening panel, with larger low-cost arms."""
import gzip
import json
import sys
import time
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'm1-core-l02'))
import actors
from l02_campaign import run

def main():
    exe = Path(sys.argv[1]).resolve()
    assert actors.sha(exe) == actors.read(actors.E / 'freeze.json')['exe']
    actors.W = HERE.parents[2] / 'fw1-build' / 'adapter'
    policy = actors.Actors(json.loads(subprocess.check_output([exe, 'ids'])))
    out = HERE / 'baseline'
    out.mkdir(exist_ok=True)
    for arm, count in [('light', 512), ('l0', 512), ('g2', 32), ('guide', 32)]:
        for seed in range(52000000, 52000000 + count):
            path = out / f'{arm}-{seed}.gz'
            if path.exists():
                continue
            row, _ = run(exe, policy, arm, seed)
            tmp = path.with_suffix('.tmp')
            with gzip.open(tmp, 'wt', encoding='utf8') as f:
                json.dump(row, f, separators=(',', ':'))
            tmp.replace(path)

if __name__ == '__main__':
    main()
