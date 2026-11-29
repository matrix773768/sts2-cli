"""Replay saved action indices in the independently built and hash-pinned L0.2 executable."""
import argparse
import gzip
import json
import subprocess
from train import WORLD,HERE,digest

def main():
    p=argparse.ArgumentParser()
    p.add_argument('witness',type=str)
    p.add_argument('receipt',type=str)
    a=p.parse_args()
    with gzip.open(a.witness) as f:proof=json.load(f)
    r=proof['replay']
    exe=WORLD/'core-l02-build/target/release/runs.exe'
    assert digest(exe)=='3d646ef4fb1b9d1207f71e1a6efdd441c233ab7c19efa8fae17f9e9112fed07e'
    assert r['job']['prefix']==[] and r['task']=='A'
    indices=r['actions']
    lines=subprocess.check_output([exe,'replay',str(r['seed']),HERE.parent/'m1-core-l0/w18.f32','normal'],
                  input=''.join(f'{i}\n' for i in indices).encode()).splitlines()
    assert len(lines)==len(indices)+1 and len(r['trace'])==len(indices)
    for n,(line,frame,i) in enumerate(zip(lines,r['trace'],indices)):
        o=json.loads(line)
        assert o['step']==n and o['stop'] is None and o['menu']==frame['menu'] and o['board']==frame['board']
        assert i==frame['index'] and 0<=i<len(o['menu'])
        run,board=frame['run'],frame['board']
        resources=o['state']
        for k in ('hp','max_hp','gold','potions','relics'):
            assert resources[k]==(board or run)[k]
        assert resources['deck']==[[c['kind'],c['level'],c['enchantments'],c['affliction']] for c in run['deck']]
    first=json.loads(lines[0])['state']
    assert first['hp']==first['max_hp']==80 and first['gold']==99 and len(first['deck'])==10
    final=json.loads(lines[-1])
    assert final['stop']==r['status']=='Victory' and final['state']['hp']==r['end']['hp']
    row=dict(seed=r['seed'],policy_rng=r['rng'],policy_sha256=proof['weights'],exe_sha256=digest(exe),steps=len(indices),
             start=first,final=final['state'],outcome=final['stop'],act_bosses=r['boss_pass'],trace_match=True)
    with open(a.receipt,'w',encoding='utf8') as f:json.dump(row,f,indent=1)
    print(r['seed'],len(indices),final['stop'])

if __name__=='__main__':main()
