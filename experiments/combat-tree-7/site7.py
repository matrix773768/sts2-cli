"""Current historical research authority. Never write into ancestor slots."""
from pathlib import Path
import sys,os
SIX=Path(__file__).resolve().parent.parent/'combat-tree-6'
sys.path.insert(1,str(SIX))
import site6 as six,run6 as pilot
from site6 import *
from play5 import flat,cpu,path
from fractions import Fraction as F
from collections import defaultdict,Counter
from contextlib import contextmanager
import math,random,traceback
sys.path.insert(1,str(T5))
from witness5 import Reader,ref,words,won
from cold5 import code
R6=six.OUT
HOME=Path(__file__).resolve().parent
OUT=LOG/'combat-tree-7'/os.environ.get('TREE7_RUN','run01')
assert OUT.resolve().parent==LOG/'combat-tree-7' and __debug__ and R6.name=='run01'
DOC=ROOT/'docs/combat-tree-7' if OUT.name=='run01' else OUT/'tables'
env5.OUT=OUT;env5.DOC=DOC
BASE='1dbb89affb20ece93b3ec3725881ace5b4188271'
STAMP='aebdd97a3a78ea43e36d7d28be0460892bb780db98cae00cfa0bdeacc67f4caa'
BRANCH='research/m1-rep-9d2a'
START='2026-12-28T17:47:28+08:00'
def elapsed7():return (datetime.now().astimezone()-datetime.fromisoformat(START)).total_seconds()
def past(n):return get(R6/n)
def pins():
    six.pins();assert digest(R6/'closed.json')==STAMP
    for n,(sz,h)in past('closed.json')['code'].items():assert digest(SIX/n)==h
    for k in 'bc':
        m=past(f'build/{k}/meta.json')
        assert digest(R6/f'build/{k}/serve.exe')==m['sha']and digest(R6/f'build/{k}/serve.rs')==m['source']
    assert digest(LIB)==past('start.json')['lib']
    assert digest(V35/'full.exe')==get(V35/'build.json')['full']if 'full'in get(V35/'build.json')else True
def sh(*args):return subprocess.check_output(['git',*args],cwd=ROOT).decode().strip()
def makekeys(r,k,family):return number('tree7',family,r['entry'],k)
def rotate(names,i):
    j=(i//2)%len(names);q=list(names[j:])+list(names[:j])
    return q if i%2==0 else list(reversed(q))
def launch():
    guard();pins();assert sh('rev-parse','HEAD')==BASE and sh('branch','--show-current')==BRANCH
    z=past('start.json');meta=ro('roles.json')
    assert z['worlds']==digest(R6/'pool.gz') and z['weights']==prev('start.json')['weights']
    assert z['pilot']==digest(R4/'groups/pilot.gz') and z['native']==digest(R4/'groups/native.gz')
    r=past('pool.gz');x=get(PREV/'real/source.gz')['rows'];a=group('pilot');n=group('native')
    assert len({v['master']for v in a+r+n})==len(r)+len(a)+len(n)==184
    assert all(v['split']==1 and v['room']=='Normal' and not v['state'][124]for v in r)
    assert all(v['split']==0 for v in a)
    used={x[i]['master']for l in get(B/'val5/plan.gz')['parts']for i in l}
    assert len(used)==91 and meta['origin']==digest(PREV/'real/source.gz')
    banned={u['master']for v in get(H/'roster.gz')['data'].values()for u in v}
    assert len(banned)==136
    ban=banned|used|{group('test')[i]['master']for i in z['blocked']}
    assert not (ban&{v['master']for v in r})
    # Keep the entire historical cohort. No criterion involving favorable or unfavorable outcomes.
    seen=sorted({int(t['pos'])//4 for t in tab(SIX.parents[1]/'docs/combat-tree-6/SWITCH.csv')})
    plan=dict(begin=START,launch=now(),free=watch(),base=BASE,branch=BRANCH,t6=STAMP,models=z['weights'],lib=z['lib'],
      driver=digest(V35/'service.exe'),trace=digest(V35/'full.exe'),loader=past('build/c/meta.json')['sha'],
      pilot=z['pilot'],cohort=z['worlds'],native=z['native'],observed6=seen,subset=len(r)-len(seen),test=128,
      dev='24 engineering pilot masters in TREE4. Prior TREE5 focused diagnostics only. No tuning on transfer outcomes.',
      role='Historical DEV split1 only. Unchanged TREE6 roster. Additional readout excluding all TREE6 switch masters. No split 2, no training, no promotion.',
      timing='3-4 h from start. Preserve review and seal. 100 GB floor, 8GB job, no push. Native ratio check per game.',
      objective='cumulative paid before healing, unbounded math. Finite native guard requires worst < life.',
      steps=['oracle and cost pilot','whole-legal challenge','frozen policy lower and partial improvements','budget allocation','locked migration','independent reproduction'])
    save('start.json',plan)
    print(plan['begin'],plan['subset'],plan['free'],elapsed7())
if __name__=='__main__':launch()
