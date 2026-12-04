"""Run the sealed REP-12F evaluation panels."""

import sys
import time
from collections import defaultdict

import numpy as np
import torch

from fv_contract import ASSET, OUT, RAW, RESERVE, SPLITS, bindings, check_seeds, read, sha, write
from fv_diagnose import candidate_panel, encoder_gate, gate, history
from fv_learning import Inventory, assign_old, error_summary, load_panel, old_model, prediction
from fv_model import Residual
from fv_panel import act_panel, battles, clustered, comparison, merge_battle_stages
from fv_runtime import roots
from fv_witness import run as witnesses


def seal(name, contents):
    path = OUT / name
    if path.exists():
        assert read(path) == contents, path
    else:
        write(path, contents)
    return contents


def select():
    assert read(OUT / 'engineering.json')['passed']
    eligible = []
    for n in (16384, 65536):
        path = OUT / f'train-{n}.json'
        if path.is_file() and (fit := read(path))['complete']:
            eligible.append(fit)
    assert eligible, 'No paired main-scale fit has completed'
    def combined(fit):
        return sum(x['dev']['rmse'] for x in fit['selected'].values()) / 2
    chosen = min(eligible, key=combined)
    weights = {k: v['weight'] for k, v in chosen['selected'].items()}
    for pin in weights.values():
        assert sha(ASSET / pin['path']) == pin['sha256']
    return seal('evaluation-seal.json', dict(
        scale=chosen['scale'], weights=weights,
        checkpoints={k:v['step'] for k,v in chosen['selected'].items()},
        matched_updates={str(f['scale']):dict(latest=f['latest'],steps=f['actual_steps'],paired=f.get('paired'))
                         for f in eligible},
        candidate_scales={str(f['scale']):combined(f) for f in eligible},
        rule='Joint scale minimizes mean of B/C arm-specific dev-best RMSE. Excludes the smoke fit.',
        natural={'world_start':4220000000,'worlds':512},
        cost={'split':'gate','worlds':20,'match':'closest actual CPU per battle to C'},
        battles={'split':'battle','worlds':96},
        act_rule={'min_C_minus_B_hp':.20, 'min_C_minus_B_hp_lower':-.05,
                  'min_C_minus_A_hp_lower':-.10,'min_C_minus_A_win':-.01,
                  'min_deployable_candidate_C_minus_B':0.0,'min_remaining_s':1200}))


def natural(sealed):
    torch.set_num_threads(4)
    inv = Inventory()
    panel = load_panel('confirm', None, inv)
    assert {row[0] for row in panel.metadata} == set(range(4220000000, 4220000512))
    targets = panel.targets.numpy()
    table = torch.as_tensor(np.asarray(inv.table, np.float32))
    groups = max(2, int(table[:,0].max().item()) + 1)
    assign_old((panel,), old_model('cpu'), table, groups)
    predictions = {'A': panel.old.numpy()}
    for arm, pin in sealed['weights'].items():
        model = Residual().eval()
        assert sha(ASSET / pin['path']) == pin['sha256']
        ck = torch.load(ASSET / pin['path'], map_location='cpu', weights_only=False)
        assert ck['arm'] == arm and ck['step'] == sealed['checkpoints'][arm]
        model.load_state_dict(ck['model'])
        predictions[arm] = prediction(model, arm, panel, table, groups)
    errors = {arm: y - targets for arm, y in predictions.items()}
    at_same_step = {}
    for scale, entry in sealed['matched_updates'].items():
        checkpoints = {'latest':entry['latest']}
        if entry['paired']:
            checkpoints['paired_dev_best'] = entry['paired']['weight']
        for label, pin in checkpoints.items():
            path = ASSET / pin['path']
            assert sha(path) == pin['sha256']
            ck = torch.load(path, map_location='cpu', weights_only=False)
            both = {}
            matched = {}
            for arm, state in ck['models'].items():
                model = Residual().eval()
                model.load_state_dict(state)
                both[arm] = prediction(model, arm, panel, table, groups) - targets
                matched[arm] = error_summary(both[arm])
            matched['C-B'] = clustered([row[0] for row in panel.metadata],
                                      (np.abs(both['C'])-np.abs(both['B'])).tolist())
            at_same_step[scale+'/'+label] = dict(step=ck['step'], errors=matched, weight=pin)
    strata = defaultdict(list)
    for i, row in enumerate(panel.metadata):
        world, _, _, room, enc, turn, deck, _ = row
        labels = ['all', 'room/' + (room if room in ('Elite','Boss') else 'ordinary'),
                  'turn/' + ('1–2' if turn <= 2 else '3–4' if turn <= 4 else '5+'),
                  'deck/' + ('≤12' if deck <= 12 else '13–16' if deck <= 16 else '17+'),
                  'hp/' + ('≤20' if panel.hp[i] <= 20 else '21–40' if panel.hp[i] <= 40 else '41+'),
                  'encounter/' + enc]
        for label in labels:
            strata[label].append(i)
    results = {}
    for label, indices in strata.items():
        worlds = [panel.metadata[i][0] for i in indices]
        results[label] = dict(worlds=len(set(worlds)), errors={k:error_summary(v[indices]) for k,v in errors.items()})
        if label in ('all','room/ordinary','room/Elite','room/Boss'):
            results[label]['paired_mae'] = {
                b+'-'+a:clustered(worlds,(np.abs(errors[b][indices])-np.abs(errors[a][indices])).tolist())
                for a,b in (('A','B'),('A','C'),('B','C'))}
    trace = RAW / 'natural-confirm-predictions.json.gz'
    write(trace, [[*row, float(panel.hp[i]), float(targets[i]), *[float(v[i]) for v in predictions.values()]]
                  for i, row in enumerate(panel.metadata)])
    write(OUT / 'natural-confirm.json', dict(sealed=sealed, counts=panel.counts, source=panel.source,
          columns=['world','fight_step','c_step','room','encounter','turn','deck','potions','hp','terminal','A','B','C'],
          strata=results, matched_updates=at_same_step, artifact=bindings(trace)))
    print('natural confirm', results['all'], flush=True)


def cost_pilot(sealed):
    arms = ('A','B','C','O48','O64','O96')
    battles('cost-pilot', roots('gate',20), arms, sealed['weights'])
    x = read(OUT / 'cost-pilot.json')
    cpu = {arm:info['clock']['cpu']/x['battles'] for arm,info in x['arms'].items()}
    assert all(not info['clock']['reused_blocks'] for info in x['arms'].values()), 'Cost pilot needs a fresh timing pass'
    chosen = min(arms[3:], key=lambda k:abs(cpu[k]-cpu['C']))
    return seal('cost-choice.json', dict(chosen=chosen, seconds_per_battle=cpu, panel='cost-pilot.json',
                contract='actual total native execution/replay plus inference CPU, before battle/Act I results'))


def confirm_act(sealed):
    battle = read(OUT / 'battle.json')
    cand = read(OUT / 'candidate-rank.json')
    over_b = comparison(battle,'C','B')
    over_a = comparison(battle,'C','A')
    cand_diff = cand['strata']['deployable']['realized_pick_hp_difference'].get('C-B', {}).get('mean')
    rule = sealed['act_rule']
    chosen = read(OUT / 'cost-choice.json')['chosen']
    checks = dict(
        HP_over_B=over_b['hp']['mean'] >= rule['min_C_minus_B_hp'],
        lower_HP_over_B=over_b['hp']['ci95'][0] >= rule['min_C_minus_B_hp_lower'],
        lower_HP_over_A=over_a['hp']['ci95'][0] >= rule['min_C_minus_A_hp_lower'],
        deaths_over_A=over_a['win']['mean'] >= rule['min_C_minus_A_win'],
        fixed_menu_over_B=cand_diff is not None and cand_diff >= rule['min_deployable_candidate_C_minus_B'],
        remaining=time.time() <= RESERVE-rule['min_remaining_s'])
    start = SPLITS['act'][0]
    n = 1024
    check_seeds(range(start,start+n))
    decision = seal('act-decision.json', dict(proceed=all(checks.values()), checks=checks,
        observed=dict(C_minus_B_hp=over_b['hp'],C_minus_A_hp=over_a['hp'],C_minus_A_win=over_a['win'],
                      fixed_menu_C_minus_B=cand_diff),
        first=start,worlds=n,arms=['A','B','C',chosen],weights=sealed['weights']))
    if decision['proceed']:
        act_panel('act', decision['arms'], sealed['weights'], start, n)
    else:
        print('Act I remains sealed',checks,flush=True)


def main(mode):
    if mode == 'gate':
        return gate()
    if mode == 'witness':
        return witnesses()
    if mode == 'encoder':
        return encoder_gate()
    if mode == 'smoke':
        weights = {k:v['weight'] for k,v in read(OUT / 'train-4096.json')['selected'].items()}
        entries = roots('gate',4)
        return battles('smoke',entries,('A','B','C','O48','12C','P10'),weights)
    if mode == 'historical-smoke':
        weights = {k:v['weight'] for k,v in read(OUT / 'train-4096.json')['selected'].items()}
        return history(weights,'historical-smoke')
    if mode == 'rank-smoke':
        weights = {k:v['weight'] for k,v in read(OUT / 'train-4096.json')['selected'].items()}
        return candidate_panel(roots('gate',4),weights,'rank-smoke')
    sealed = select()
    if mode == 'select':
        return
    weights = sealed['weights']
    if mode == 'natural':
        return natural(sealed)
    if mode == 'history':
        return history(weights)
    if mode == 'cost':
        return cost_pilot(sealed)
    if mode == 'ranks':
        return candidate_panel(roots('battle',96), weights)
    if mode == 'battle':
        chosen = read(OUT / 'cost-choice.json')['chosen']
        return battles('battle',roots('battle',96),('A','B','C',chosen),weights)
    if mode == 'legacy':
        return battles('legacy',roots('battle',96),('12C','P10'),weights)
    if mode == 'merge':
        return merge_battle_stages(('battle','legacy'))
    if mode == 'act':
        return confirm_act(sealed)
    raise ValueError(mode)


if __name__ == '__main__':
    main(sys.argv[1])
