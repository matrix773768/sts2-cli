"""Replay frozen general programs from model files and public messages only.

The default uses the symbolic controllers with Python's standard library.
--cuda adds the Flat model on the original PyTorch/CUDA stack. No adaptations,
updates, score queries or new random fixtures are run by this verifier.
"""
from verify_release import HERE, default_data, read, digest, guarded, receipts
from api import Question, LOOK
from factor import Controller, expand
import argparse
import sys

def replay(emit, calls):
    # Replicate the registered dispatch order, including the exact GPU batch shapes.
    def forward(keys):
        out = {}
        for offset in range(0, len(keys), 512):
            block = keys[offset:offset+512]
            qp, signal = zip(*block)
            for key, code in zip(block, emit(qp, signal), strict=True):
                out[key] = list(code)
        return out
    first = forward(sorted({(q, 2) for q, _ in calls}))
    selected = sorted({(q, s) for q, s in calls if first[q, 2][0] == LOOK})
    assert all(bit in (0, 1) for _, bit in selected)
    after = forward(selected)
    assert all(t[0] == LOOK for t in after.values())
    return [after.get((q, s), first[q, 2]) for q, s in calls], [len(first), len(after)]

def symbolic(state):
    ctrl = Controller(state)
    def run(qs, signals):
        for q, bit in zip(qs, signals, strict=True):
            pattern = ctrl.skeleton(q, bit)
            program = expand(ctrl.keys, q, pattern)
            # Preserve the requested observation before an unresolved role error.
            if pattern[:1] == (LOOK,) and program[:1] != (LOOK,):
                program = (LOOK,) + program
            yield program
    return run

def verify(x, data, assets, cuda):
    assert __debug__ and 'lesson' not in sys.modules
    def bound(name, known=None):
        p = guarded(data, name)
        size, h = assets[name]
        assert p.stat().st_size == size and digest(p) == h
        if known is not None:
            assert h == known, name
        return p
    cfg = read(x/'freeze.json')
    assert digest(x/'freeze.json') == (x/'freeze.sha256').read_text().split()[0]
    for filename in ('api.py','induce.py','factor.py','flat.py'):
        assert digest(x/filename) == cfg['code'][filename]
    sent = read(bound('accept/sent.json'))
    saved = read(bound('accept/predictions.json'))['files']
    items = read(bound('accept/questions.gz', sent['questions']))
    calls = [(Question(*q), bit) for q, bit in items]
    if cuda:
        from flat import Flat, seed_all, torch
        assert torch.cuda.is_available()
    result = {}
    for arm in cfg['arms']:
        if arm == 'flat' and not cuda:
            continue
        packets = n = 0
        for seed in cfg['seeds']:
            for step in cfg['steps']:
                if arm == 'flat':
                    seed_all(seed)
                    key = f'learn/flat/{seed}/{step}.pt'
                    p = bound(key, cfg['weights'][key])
                    checkpoint = torch.load(p, map_location='cuda', weights_only=True)
                    assert checkpoint['step'] == step
                    model = Flat().to('cuda')
                    model.load_state_dict(checkpoint['weights'], strict=True)
                    emit = model.eval().generate
                else:
                    cap = {'bind':0, 'bind96':32}[arm]
                    key = f'bind/{cap}/{seed}/{step:05d}.json'
                    entry = read(bound(key, cfg['weights'][key]))
                    assert (entry['step'], entry['cap'], entry['seed']) == (step, cap, seed)
                    emit = symbolic(entry['model'])
                codes, calls_used = replay(emit, calls)
                recorded = f'output/{arm}/{seed}/{step}/general.gz'
                prior = read(bound('accept/'+recorded, saved[recorded]))
                assert (prior['arm'], prior['s'], prior['step'], prior['name']) == (arm, seed, step, 'general')
                assert calls_used == prior['physical'] and codes == prior['code'], key
                assert not any(prior['meter'].values())
                packets += 1
                n += len(codes)
            print('matched', arm, seed, packets, n, flush=True)
        assert packets == len(cfg['seeds'])*len(cfg['steps'])
        result[arm] = [packets, n]
    return result

if __name__ == '__main__':
    from pathlib import Path
    if not __debug__:
        raise RuntimeError('Do not disable assertions')
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', type=Path, default=default_data(HERE))
    parser.add_argument('--cuda', action='store_true')
    options = parser.parse_args()
    _, files = receipts(HERE)
    v = verify(HERE, options.data, files, options.cuda)
    expected = read(HERE/'weights-readback.json')
    assert expected['verifier'] == digest(HERE/'verify_weights.py')
    assert v == {arm: expected['counts'][arm] for arm in ('flat','bind','bind96') if options.cuda or arm!='flat'}
    print('general programs verified', v)
