"""Immutable clock, source splits and inherited assets for REP-12H-NIGHT."""

import os
import re
import sys
from datetime import datetime
from pathlib import Path

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
for path in ('FutureValue','RelativeValue'):
    sys.path.insert(1,str(HERE.parent/path))
from fv_contract import ASSET, bindings, read, sha, write

BASE='e8b405a09f0a9da00f8841fefb40c2995a9a9754'
REPRO=os.environ.get('REP12H_REPRO_ID')
if REPRO:
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,31}',REPRO):
        raise ValueError('Invalid REP12H_REPRO_ID')
    clock=datetime.fromisoformat(os.environ['REP12H_REPRO_START'])
    if clock.tzinfo is None:
        raise ValueError('REP12H_REPRO_START requires a UTC offset')
else:
    clock=datetime.fromisoformat('2026-12-04T23:42:13+08:00')
TAG='rep12h-repro-'+REPRO if REPRO else 'rep12h-night-v1'
OUT=REPO/'experiments'/('m1-rep-12h-repro-'+REPRO if REPRO else 'm1-rep-12h-night')
RAW=ASSET/'experiment-logs'/TAG
WEIGHTS=ASSET/'checkpoints'/TAG
BUILD=ASSET/'engine-builds'/TAG
SOURCE=ASSET/'engine-builds/rep12g-v1/engine'
EXE=BUILD/'target/release/rep12h_night.exe'
START=clock.timestamp()
END=START+540*60
ARCHIVE=END-45*60
CONFIRM=ARCHIVE-45*60
SPLITS={
    'h0':(4293700000,96),
    'r_pilot':(4293800000,128),
    'r_train':(4293900000,8192),
    'r_dev':(4294000000,512),
    'r_offline':(4294100000,512),
    'battle_dev':(4294200000,160),
    'battle_hold':(4294300000,256),
    'v_train':(4294400000,50000),
    'v_dev':(4294500000,512),
    'act_hold':(4294600000,4096),
    'f_dev':(4294700000,128),
}
FORBIDDEN=((4291401024,4291404096),(4292700000,4292701024),(4293600000,4293601024))
WORKERS=14
R_EXTRA=48


def freeze_file(name,data):
    import json
    path=OUT/name
    if path.exists():
        assert read(path)==json.loads(json.dumps(data)),path
    else:
        write(path,data)
    return read(path)


def verify_seed(split,seed):
    base,num=SPLITS[split]
    assert base<=seed<base+num and all(not a<=seed<b for a,b in FORBIDDEN)


def freeze():
    old=REPO/'experiments/m1-rep-12g'
    assets=read(old/'protocol.json')['frozen']
    g=read(old/'build.json')
    f=read(REPO/'experiments/m1-rep-12f/build.json')
    for v in [*assets.values(),g['collector'],g['environment'],g['executable'],f['executable']]:
        assert sha(ASSET/v['path'])==v['sha256'],v['path']
    historical={}
    for directory,names in {
        'm1-rep-12b-night':['protocol.json','final-seal.json','generation-one-choice.json','fixed-data-extension-contract.json'],
        'm1-rep-12d':['protocol.json','diagnostic-pause-index.json.gz','architecture-audit.md'],
        'm1-rep-12f':['historical-case.json','mechanism-witnesses.json'],
        'm1-rep-12g':['conditional-gate.json','pilot-noise.json','labels-dev.json','encoder-gate.json'],
    }.items():
        for name in names:
            p=REPO/'experiments'/directory/name
            if p.exists():historical[p.relative_to(REPO).as_posix()]=sha(p)
    return freeze_file('protocol.json',dict(
        base=BASE,start=START,deadline=END,archive=ARCHIVE,confirmation_reserve=CONFIRM,
        minutes=540,quiet=False,resource_basis='explicit REP-12H-NIGHT authorization to maximize available performance',
        game='v0.113.0',domain='A10 Ironclad Act I',assets=assets,paired_engine=g,native_future=f,
        historical_ledgers=historical,splits=SPLITS,forbidden=FORBIDDEN,
        r=dict(deterministic_transfers=32,random_classification_transfers=R_EXTRA,prefer_teacher='A32'),
        f=dict(priority='trial and conditional next C before considering deployment'),
        v=dict(producer='A32',milestones=[16384,65536,262144],updates=[2048,4096,8192,16384])))
