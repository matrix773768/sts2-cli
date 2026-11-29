"""Validate C-only synthetic roots and legal effects before enabling them on the single training line."""
import json
import sys
from pathlib import Path
import torch
from ppo import update
from train import HERE,WORLD,Runner,Policy,job,digest

def main():
    build=WORLD/'fw1-build'
    runner=Runner(build/'target/release/fw1.exe',build/'practice-probe',1)
    runner.practice_exe=WORLD/'fw1-practice-build/target/release/practice.exe'
    cp=torch.load(build/'trajectory/decisions-1000000.pt',weights_only=False)
    net=Policy();net.load_state_dict(cp['model']);net.export(runner.weights)
    jobs=[]
    for i,(seed,prefix,_,_,_) in enumerate(cp['state']['roots'][-16:]):
        jobs.append(dict(job(seed,4000000+i,'C',prefix),synthetic=True))
    rows,data=runner.collect(jobs,True)
    assert len(data)>0 and all(r['status'] in ('Death','BattleVictory') for r in rows)
    # Compare legal opening projections before and after adding a package, same world and prefix.
    for j in jobs[:4]:
        normal,_=runner.collect([dict(j,mode='trace',synthetic=False)])
        synth,_=runner.collect([dict(j,mode='trace')])
        a,b=normal[0]['trace'][0]['run'],synth[0]['trace'][0]['run']
        assert len(b['deck']) in (len(a['deck'])+2,len(a['deck'])+3)
        for k in ('hp','max_hp','gold','potions','relics','act','floor','map','route'):
            assert a[k]==b[k],k
    parity=update(net,torch.optim.Adam(net.parameters()),data)['parity']
    receipt=dict(sha256=digest(runner.practice_exe),parity=parity,legal_decisions=len(data),episodes=len(rows),recipe_variants=4,
                 natural_prefix_resource_replay=True,model=digest(runner.weights))
    text=json.dumps(receipt,indent=1)
    (HERE/'evidence/practice-check.json').write_text(text)
    print(text)

if __name__=='__main__':main()

