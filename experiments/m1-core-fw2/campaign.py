"""Resume the bounded B arm from the sealed A fork; capture milestones at exact common decision counts."""
import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
import torch
from train import HERE,WORLD,digest

BASE=WORLD/'fw1-build/trajectory'
BRANCH=WORLD/'fw2-work/outside-fixed'
ORIGIN=BASE/'decisions-100000.pt'

def state(path):
    return torch.load(path,weights_only=False,map_location='cpu')['state']

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--prepare',action='store_true')
    args=p.parse_args()
    if args.prepare:
        if (HERE/'protocol.json').exists():
            spec=json.loads((HERE/'protocol.json').read_text())
            assert spec['fixed_reward']['scale']==1 and not spec['fixed_reward']['annealing']
            BRANCH.mkdir(parents=True,exist_ok=True)
            if not (BRANCH/'latest.pt').exists():
                handoff=HERE/'handoff/update-198.pt'
                assert digest(handoff)==spec['transition']['hash']
                shutil.copyfile(handoff,BRANCH/'latest.pt')
            return
        raise FileNotFoundError('Restore the sealed fixed-reward protocol.json before preparing the branch')
    spec=json.loads((HERE/'protocol.json').read_text())
    target=spec['targets'][-1]
    def run(minutes,finish_match):
        with (BRANCH/'training.log').open('a') as log:
            cmd=[sys.executable,'-B',HERE/'train.py','--out',BRANCH,'--minutes',str(minutes)]
            if finish_match:cmd+=['--stop-at',str(target)]
            subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True)
    for limit in (3600,3960):
        for attempt in range(2):
            st=state(BRANCH/'latest.pt')
            left=limit-(st['cost']-spec['origin_cost'])
            if left<=0 or (limit>3600 and st['total']>=target):break
            try:run(left/60,limit>3600);break
            except subprocess.CalledProcessError:
                if attempt:raise
                time.sleep(2)
    print('B sealed',state(BRANCH/'latest.pt')['total'],flush=True)

if __name__=='__main__':main()
