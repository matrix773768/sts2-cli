"""Check restart parity, terminal GAE and actual accepted public bindings by menu category."""
from collections import Counter
import json
import struct
import tempfile
from pathlib import Path
import torch
from train import WORLD,HERE,Runner,Policy,digest
from ppo import read

def main():
    build=WORLD/'fw1-build'
    # Independent re-execution of update one, from saved warm parameters, RNG and pool.
    cp,replica=[torch.load(p,weights_only=False) for p in
                (HERE/'main/latest.pt',build/'verify-resume/latest.pt')]
    equal_model=all(torch.equal(p,replica['model'][k]) for k,p in cp['model'].items())
    equal_adam=all(torch.equal(v,replica['optimizer']['state'][k][name])
                   for k,s in cp['optimizer']['state'].items() for name,v in s.items())
    equal_rng=cp['random']==replica['random'] and torch.equal(cp['torch'],replica['torch'])
    assert equal_model and equal_adam and equal_rng
    warm=torch.load(HERE/'main/warm.pt',weights_only=False)
    delta=max((v-warm['model'][k]).abs().max().item() for k,v in cp['model'].items())
    assert delta>0
    # Two terminal steps: V=[0.2,0.3], r=[0.002,1].
    with tempfile.TemporaryDirectory(dir=build) as d:
        fixture=Path(d)/'batch'
        b=struct.pack('<IB',2,0)
        for v,r in ((.2,.002),(.3,1.)):
            b+=struct.pack('<3H3fHHfH',1,1,0,0.,v,r,1,1,0.,2)
        fixture.write_bytes(b)
        adv=[row[8] for row in read(fixture)]
        assert abs(adv[1]-.7)<1e-6 and abs(adv[0]-(.002+.3-.2+.97*.7))<1e-6
    runner=Runner(build/'target/release/fw1.exe',build/'binding-audit',1)
    main=torch.load(build/'trajectory/decisions-300000.pt',weights_only=False)
    net=Policy();net.load_state_dict(main['model']);net.export(runner.weights)
    import gzip
    with gzip.open(build/f'trajectory/dev-{main["state"]["update"]}.gz') as f:panel=json.load(f)
    counts=Counter();controlled=Counter();forced=Counter();applied=Counter()
    for r in panel[:12]:
        rows,_=runner.collect([dict(r['job'],mode='trace')])
        replay=rows[0]
        assert all(r[k]==replay[k] for k in ('actions','roots','end','status'))
        for frame in replay['trace'][:len(r['actions'])]:
            i=frame['index'];menu=frame['menu'];phase=frame['run']['phase']
            assert 0<=i<len(menu)
            counts[phase]+=1
            forced[phase]+=len(menu)==1
            controlled[phase]+=len(menu)>1
            applied[menu[i].split()[0]]+=1
    receipt=dict(exact_resume=dict(model=equal_model,adam=equal_adam,rng=equal_rng),param_delta=delta,
                 two_step_gae=adv,first_batch=cp['state']['curve'][0]['parity'],audit_model=digest(runner.weights),
                 replayed_seeds=[r['seed'] for r in panel[:12]],accepted=counts,forced=forced,multi_action=controlled,
                 action_types=applied)
    (HERE/'evidence/checks.json').write_text(json.dumps(receipt,indent=1))
    print(json.dumps(receipt))

if __name__=='__main__':main()
