"""Finish the authorized wall budget, then verify and locally commit the final evidence."""
import argparse
import json
import msvcrt
import os
import subprocess
import sys
import time
from pathlib import Path
import torch
from train import HERE,WORLD

CORE=HERE.parents[1]
BRANCH='research/m1-core5a'
PATHS=['experiments/m1-core-fw1','docs/m1-core-fw1-first-win.md','docs/m1-core-v2.0.md']

def git(*args):
    return subprocess.check_output(['git','-C',CORE,*args],text=True).strip()

def active(path):
    with path.open('a+b') as f:
        f.seek(0)
        try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:return True
        f.seek(0)
        msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
        return False

def main():
    build=WORLD/'fw1-build'
    live=build/'trajectory'
    target=7200
    # A surviving writer owns its own budget. After an interruption, resume
    # from the last atomic checkpoint for the unspent wall time.
    retries=0
    while True:
        while active(live/'writer.lock'):time.sleep(30)
        s=torch.load(live/'latest.pt',weights_only=False)['state']
        left=target-s['cost']
        if left<=5:break
        if retries>=2:raise RuntimeError('Training did not finish after two recoveries')
        retries+=1
        with (build/'recovery.log').open('a') as log:
            proc=subprocess.run([sys.executable,'-B',HERE/'train.py','--out',live,'--minutes',str(left/60)],stdout=log,stderr=subprocess.STDOUT)
        if proc.returncode:time.sleep(5)
    subprocess.run([sys.executable,'-B',HERE/'report.py','--final'],check=True)
    ledger=json.loads((HERE/'evidence/ledger.json').read_text())
    assert ledger['decisions']==s['total'] and sum(ledger['tasks'].values())==s['total']
    assert git('branch','--show-current')==BRANCH
    git('add','--',*PATHS)
    subprocess.run(['git','-C',CORE,'commit','--only','-m','CORE-FW1: seal full-budget PPO trajectory and audited Rust run evidence','--',*PATHS],check=True)
    print(git('rev-parse','HEAD'),git('status','--short'),flush=True)

if __name__=='__main__':main()
