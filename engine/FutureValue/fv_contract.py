"""Frozen REP-12F inputs and separate, absolute research clocks."""

import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(1, str(HERE.parent / 'JointTurn'))
from common import ASSET, REPO, bindings, read, sha, write

BASE = 'd317003410c5e978f33c20dbe6e2d90ed702eab7'
REPRO = os.environ.get('REP12F_REPRO_ID')
if REPRO:
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,31}', REPRO):
        raise ValueError('Invalid REP12F_REPRO_ID')
    clock = datetime.fromisoformat(os.environ['REP12F_REPRO_START'])
    if clock.tzinfo is None:
        raise ValueError('REP12F_REPRO_START requires a timezone offset')
else:
    clock = datetime(2026, 12, 4, 18, 1, 55, tzinfo=timezone(timedelta(hours=8)))
START = clock.timestamp()
END = START + 180 * 60
RESERVE = END - 30 * 60
TAG = 'rep12f-repro-' + REPRO if REPRO else 'rep12f-v1'
OUT = REPO / 'experiments' / ('m1-rep-12f-repro-' + REPRO if REPRO else 'm1-rep-12f')
RAW = ASSET / 'experiment-logs' / TAG
BUILD = ASSET / 'engine-builds' / TAG
MODELS = ASSET / 'checkpoints' / TAG
EXE = BUILD / 'target/release/rep12f.exe'
ORIGIN = ASSET / 'trajectories/rep12a-v1'
SOURCE = ASSET / 'engine-builds/rep12c-v1/engine'
PREV = REPO / 'experiments/m1-rep-12d'
OLD_CASES = ASSET / 'experiment-logs/rep12a-v1/case-menus.json.gz'
RESERVED = (4291401024, 4291404095)
SPLITS = {'gate': (4292500000, 24), 'battle': (4292600000, 128), 'act': (4292700000, 4096)}
ARCHIVED = {'train': (4200000000, 38000), 'dev': (4210000000, 512), 'confirm': (4220000000, 512)}


def check_seeds(seeds):
    assert all(0 <= seed < 2**32 and not RESERVED[0] <= seed <= RESERVED[1] for seed in seeds)


def freeze():
    previous = read(PREV / 'protocol.json')['frozen']
    chosen = read(REPO / 'experiments/m1-rep-12e/protocol.json')['frozen']
    frozen = {k: chosen[k] for k in ('value','greedy','open','combat','card_rewards','outside','outside_metadata','proof_engine')}
    frozen['12c'] = previous['base_probe']
    frozen['p10'] = read(PREV / 'formal-seal.json')['probe']
    frozen['r64_engine'] = read(REPO / 'experiments/m1-rep-12e/build.json')['executable']
    for pin in frozen.values():
        assert sha(ASSET / pin['path']) == pin['sha256'], pin['path']
    design = dict(base=BASE,start=START,deadline=END,reserve=RESERVE,game='v0.113.0',frozen=frozen,
        source_collector=sha(SOURCE/'src/bin/collect.rs'),reserved_12d=RESERVED,splits=SPLITS,archived_splits=ARCHIVED,
        private_asset_index=sha(PREV/'diagnostic-pause-index.json.gz'),historical_source=bindings(OLD_CASES),
        search=dict(backend='12A.1 open search, A32',turn_limit=32,reference_required=True,legacy_interpolation=False),
        mechanism=dict(max_cards=4,max_targets=8,screen='public probability, known placement and visible mechanic magnitude',
            common_ready='native before-draw isolation followed by zero-draw turn-start tail',
            endpoint='effect of one native legal play; random or choice stops with a missing mask'),
        training=dict(label='already realized combat settlement HP under frozen U5313',
            scales=[4096,16384,65536],paired_seed=12060,batch=160,lr=0.0007,optimizer='AdamW',
            selection='Each arm selects minimum RMSE on same original REP-12A development sources and same update milestones.'),
        extra_open_caps=[48,64,96],act_condition='only when C provides independent same-root evidence over A and B and reserves fit')
    path=OUT/'protocol.json'
    if path.exists():
        import json
        assert read(path)==json.loads(json.dumps(design))
    else:
        write(path,design)
    return design
