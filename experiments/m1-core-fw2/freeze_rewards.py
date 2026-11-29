"""Amend the registered protocol at a verified, still-undecayed complete update."""
import json
from pathlib import Path
import torch
from train import HERE,WORLD,digest

def main():
    old=json.loads((HERE/'handoff/original-protocol.json').read_text())
    a=HERE.parent/'m1-core-fw1/evidence'
    witness=a/'first-train-sampled.pt'
    frozen=torch.load(witness,weights_only=False)
    strict=frozen['state']['total']
    assert strict==frozen['decisions']==3392658 and frozen['state']['update']==822
    original=torch.load(a/'resume.pt',weights_only=False)['state']
    assert list(original['wins'])==['train-sampled']
    first=original['wins']['train-sampled']
    assert first['update']==822 and first['decisions']==strict
    assert original['curve'][822]['tasks']['A']['status']['Victory']>=1
    next_total=original['curve'][822]['total']
    pre=HERE/'handoff/update-198.pt'
    b=torch.load(pre,weights_only=False)['state']
    assert b['wins']=={} and b['total']==821482 and b['update']==198
    assert digest(WORLD/'fw2-work/outside-fixed/latest.pt')==digest(pre)
    old['baseline_files'][str(strict)]=witness.name
    old['baseline_hashes'][str(strict)]=digest(witness)
    old['targets']=sorted(set(old['targets']+[strict]))
    old.update(strict_last=strict,last_full_weight_before_decay=next_total,first_decayed_update=824,
               fixed_reward=dict(gamma=1.,combat_lambda=.97,outside_lambda=.97,scale=1.,floor=.002,boss=.05,victory=1.,practice_loss=.4,annealing=False),
               transition=dict(update=b['update'],total=b['total'],wins=b['wins'],hash=digest(pre),trained_with_decay=False),
               candidate='last matched pre-win actor; final full-budget comparison is exploratory',
               exploratory_greedy_first=74000000,exploratory_sample_first=75000000)
    (HERE/'protocol.json').write_text(json.dumps(old,indent=1))
    print(strict,next_total,b['total'])
if __name__=='__main__': main()
