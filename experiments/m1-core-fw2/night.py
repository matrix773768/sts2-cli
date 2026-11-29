"""Start or resume the chosen line for additional wall minutes, with two bounded crash retries."""
import argparse
import json
import msvcrt
import shutil
import subprocess
import sys
from pathlib import Path
import torch
from train import HERE,WORLD,digest

def cost(path):return torch.load(path,weights_only=False,map_location='cpu')['state']['cost']

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--minutes',required=True,type=float)
    p.add_argument('--arm',choices=['A','B'])
    p.add_argument('--out',type=Path)
    args=p.parse_args()
    if args.minutes<=0:raise ValueError('Choose a positive budget')
    ev=HERE/'evidence'
    rec=json.loads((ev/'recommendation.json').read_text())
    arm=args.arm or rec['arm']
    records=json.loads((ev/'comparison.json').read_text())
    if arm==rec['arm']:
        model=dict(source=rec['file'],sha=rec['sha'])
    else:
        model=max((r for r in records if r['arm']==arm and r['comparison_type']=='strict_fixed_reward'),key=lambda r:r['target'])
    fw1=HERE.parent/'m1-core-fw1'
    source=(ev if arm=='B' else fw1/'evidence')/model['source']
    assert digest(source)==model['sha']
    out=(args.out or WORLD/'fw2-work'/f'night-{arm}').resolve()
    out.mkdir(parents=True,exist_ok=True)
    latest=out/'latest.pt'
    with (out/'night.lock').open('a+b') as guard:
        guard.seek(0);msvcrt.locking(guard.fileno(),msvcrt.LK_NBLCK,1)
        origin=out/'origin.json'
        if origin.exists():
            assert json.loads(origin.read_text())=={'arm':arm,'origin':model['sha']}
        else:
            if latest.exists():raise ValueError('Choose a clean directory or resume the original night directory')
            origin.write_text(json.dumps({'arm':arm,'origin':model['sha']}))
        if not latest.exists():
            temp=out/'origin.partial'
            shutil.copyfile(source,temp);temp.replace(latest)
        target=cost(latest)+args.minutes*60
        entry=HERE/'train.py'
        for attempt in range(3):
            left=target-cost(latest)
            if left<=0:return
            with (out/'night.log').open('a') as log:
                result=subprocess.run([sys.executable,'-B',entry,'--out',out,'--gae','outside' if arm=='B' else 'atomic','--minutes',str(left/60)],stdout=log,stderr=subprocess.STDOUT)
            if result.returncode==0:return
        raise RuntimeError('Three launches failed; inspect night.log and resume from latest.pt')
if __name__=='__main__':main()
