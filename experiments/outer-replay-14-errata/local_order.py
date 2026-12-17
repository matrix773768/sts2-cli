"""Read-only local provenance test. Does not import a game engine or run a training job."""
import csv, gzip, hashlib, json, sys, shutil
from itertools import product
from pathlib import Path
import numpy as np
try:
    import orjson
except ImportError:
    import json as orjson

HERE = Path(__file__).resolve().parent
ARCH = HERE.with_name('outer-replay-14')/'results'
OBS = HERE.with_name('outer-replay-13a')/'results'
ASSET = HERE.parents[2]/'sts2-assets'
NEW = ASSET/'experiment-logs/outer-replay-14/main'
OLD = ASSET/'experiment-logs/outer-replay-12/night-v3'

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read(path):
    blob = path.read_bytes()
    return orjson.loads(gzip.decompress(blob) if path.suffix == '.gz' else blob)

def ref(pin):
    path = (ASSET/pin['path']).resolve()
    assert path.is_relative_to(OLD.resolve()) and path.stat().st_size == pin['bytes']
    assert digest(path) == pin['sha256']
    return read(path)

def receipts(roots, raw):
    # No normalization helper here. Index the original [world, enemy, fold, path, key] coordinates.
    lookup = {v['id']: i for i,v in enumerate(roots)}
    seen = np.zeros(raw['loss'].shape, dtype=bool)
    inventory = read(OLD/'inventory.json.gz')
    checked = 0
    for fold,phase in enumerate(('TA','TB')):
        path = OLD/f'batches/{phase}.json.gz'
        assert digest(path) == inventory[path.relative_to(OLD).as_posix()][1]
        for pin in read(path)['refs']:
            rr = ref(pin)
            payload = ref(rr['payload'])
            task = payload['cfg']['task']
            assert task == rr['t']
            i = lookup[task['id']]
            assert task['seed'] == roots[i]['seed']
            enemy = roots[i]['enemies'].index(task['enemy'])
            for item in payload['records']:
                proof = item['proof']
                combat = proof['fight']
                assert proof['verified'] and not proof['invalid'] and proof['query']['hp']=='full'
                hp = proof['entry']['entry_hp']
                assert hp == roots[i]['cap'] and combat['enc'] == task['enemy']
                a,b,c = task['moves'][item['a']]
                key = (i,enemy,fold,16*a+4*b+c,item['k'])
                assert not seen[key]
                seen[key] = True
                assert raw['loss'][key] == hp-(combat['hp'] if combat['win'] else 0)
                assert raw['dead'][key] == int(not combat['win'])
            checked += 1
            if checked % 128 == 0:
                print('receipt groups',checked,flush=True)
                assert shutil.disk_usage(ASSET).free > 100e9
    assert seen.all() and seen.size == 32768
    assert raw['loss'][0,0,1,0].tolist() == [37,38,40,35,40,47,36,64]
    assert not np.array_equal(raw['loss'][0,0,1,0],raw['loss'][0,1,0,0])
    return checked

def predictions(roots, raw):
    sys.path.insert(0,str(HERE.with_name('outer-replay-12')))
    import risk12 as r
    import torch
    r.configure('cpu')
    old = OLD/'model/predictions.json.gz'
    assert digest(old) == '6fc7b90efaaea94b667e8f60d2e81d2e4772d5c6ae39c5212dbb4acb9c7a8e72'
    locked = read(old)['transfer']
    meta = read(ARCH/'lookback.json')['panels'][1]
    assert hashlib.sha256(raw['world'].astype('<i8').tobytes()).hexdigest() == meta['world_hash']
    inputs = []
    with np.load(OBS/'scores12.npz') as prior:
        assert len(locked['rows']) == len(roots)*2
        for i,root in enumerate(roots):
            s = root['seed']
            assert raw['world'][i] == s
            library = read(OLD/f'library/transfer/{s}.json.gz')['db']
            items = {u['id']:u for u in library}
            for e,enemy in enumerate(root['enemies']):
                row = locked['rows'][2*i+e]
                q = row['question']
                assert (q['seed'],q['id'],q['enemy']) == (s,root['id'],enemy)
                assert r.sig(items[q['id']]) == q['digest']
                for label in ('V7','Mix-Card'):
                    at = list(prior['models']).index(label)
                    np.testing.assert_array_equal(row['hp'][label],prior['prediction'][i,e,at])
                for depth in (1,2,3):
                    u = items[q['id'][:-1]+str(depth)]
                    inputs.extend((r.view(u,m),enemy) for m in product(range(4),repeat=depth))
    assert r.sig([r.sig(x) for x in inputs]) == locked['input'] == meta['input']
    pack = r.batch(inputs,'cpu')
    with (ARCH/'snapshots.csv').open(encoding='utf8') as f:
        pins = {int(p['run']):p for p in csv.DictReader(f) if p['step']=='4499'}
    with np.load(ARCH/'rp12_transfer.npz') as data:
        pred = data['pred']
    for j,(pool,seed,arm) in enumerate(read(ARCH/'protocol.json')['runs'][:12]):
        path = NEW/pins[j]['path']
        assert path == NEW/f'fits/{pool}/{seed}-{arm}/4499.pt' and digest(path)==pins[j]['sha256']
        pair = torch.load(path,weights_only=True,map_location='cpu')
        model = r.load(seed)
        for h,key in enumerate(('net','ema')):
            model.load_state_dict(pair[key])
            p = r.pred(model,pack).reshape(len(roots),2,84)
            np.testing.assert_array_equal(pred[j,h],p)
        print('weight pair',j+1,flush=True)
    return pred.size

if __name__ == '__main__':
    assert __debug__ and shutil.disk_usage(ASSET).free > 100e9
    assert digest(NEW/'closed.json')=='20a70d2cba0f8b660a78034c5325ba91a3fb5f83eb29af6a6814cd1ad57cd734'
    assert digest(OLD/'closed.json')==read(OBS/'receipts12.json')['closed']
    assert digest(OLD/'inventory.json.gz')==read(OLD/'closed.json')['inventory']
    assert digest(OBS/'inputs12.json.gz')=='dfba5ea21efffaa23bb6fc952a6d8ae8cb33478ff01fef8cf5139b3f0c95179c'
    with np.load(OBS/'observed12.npz') as f:
        raw = dict(f)
    roots = read(OBS/'inputs12.json.gz')
    if sys.argv[1:] == ['--receipts']:
        print('OK receipt groups',receipts(roots,raw),'outcomes',raw['loss'].size)
    elif sys.argv[1:] == ['--weights']:
        print('OK predictions',predictions(roots,raw))
    else:
        raise SystemExit('select --receipts or --weights')
