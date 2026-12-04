"""REP-12G immutable inputs, disjoint source worlds and wall-clock limits."""

import os
import re
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(1, str(HERE.parent / 'FutureValue'))
from fv_contract import ASSET, REPO, bindings, read, sha, write

BASE = 'dbc5a3902643f1487dc2d8cd46cae37637c61cfa'
REPRO = os.environ.get('REP12G_REPRO_ID')
if REPRO and not re.fullmatch('[a-z0-9][a-z0-9-]{0,31}', REPRO):
    raise ValueError(REPRO)
START = datetime.fromisoformat(os.environ['REP12G_REPRO_START'] if REPRO else '2026-12-04T19:24:00+08:00')
if START.tzinfo is None:
    raise ValueError('Use an offset in REP12G_REPRO_START')
START = START.timestamp()
END = START + 180 * 60
RESERVE = END - 30 * 60
TAG = 'rep12g-repro-' + REPRO if REPRO else 'rep12g-v1'
OUT = REPO / 'experiments' / ('m1-rep-12g-repro-' + REPRO if REPRO else 'm1-rep-12g')
RAW = ASSET / 'experiment-logs' / TAG
BUILD = ASSET / 'engine-builds' / TAG
WEIGHTS = ASSET / 'checkpoints' / TAG
EXE = BUILD / 'target/release/rep12g.exe'
PREV = REPO / 'experiments/m1-rep-12f'
SOURCE = ASSET / 'engine-builds/rep12f-v1/engine'
SPLITS = dict(train=(4293000000, 2048), pilot=(4293100000, 48), dev=(4293200000, 144),
              confirm=(4293300000, 192), battle_dev=(4293400000, 48), battle=(4293500000, 128),
              act=(4293600000, 1024))
FORBIDDEN = [(4291401024,4291404096),(4292700000,4292701024)]
ARMS = ('BN','CN','B0','B1','C0','C1')


def source_check(split, seeds):
    first, count = SPLITS[split]
    assert all(first <= seed < first + count and all(not a <= seed < b for a,b in FORBIDDEN) for seed in seeds)


def seal(name, value):
    import json
    path = OUT / name
    if path.exists():
        assert read(path) == json.loads(json.dumps(value)), path
    else:
        write(path, value)
    return read(path)


def freeze():
    baseline = read(PREV / 'protocol.json')['frozen']
    previous = read(PREV / 'evaluation-seal.json')['weights']
    native = read(PREV / 'build.json')
    source = {name: read(PREV / f'inventory-{name}.json')['index'] for name in ('train-65536','dev-all','confirm-all')}
    for pin in [*baseline.values(),*previous.values(),native['collector'],native['executable'],*source.values()]:
        assert sha(ASSET / pin['path']) == pin['sha256'], pin['path']
    return seal('protocol.json', dict(base=BASE,start=START,reserve=RESERVE,deadline=END,game='0.113.0',
        frozen=baseline,frozen_residual=previous,frozen_native=native,natural_sources=source,
        splits=SPLITS,forbidden=FORBIDDEN,
        roots='predetermined, seed-hashed fight offsets, equally eligible natural roots with complete A32 menus',
        candidates='full routes, A choice and reference first; alternate near-score distinct mechanism or seeded random',
        labels='frozen U5313, native settlement with sampled common private root, untouched original as audit/control',
        training='shared batch order, warm-start F, BN/CN natural-step controls, B0/C0 absolute candidates, B1/C1 add relative',
        tuning=dict(eta=1,lambda_candidates=[.25,1,4],baseline_weights_seed=12070,
                    nat_batch=96,menu_batch=20,lr=.00008,max_steps=2048),
        confirmation=dict(battle_worlds=96,act_worlds=1024,min_fixed_gain=.10,min_battle_HP=.25,min_battle_lower=0,
                   min_relative_battle_lower=-.05, min_win_delta=-.01)))
