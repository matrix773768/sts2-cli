"""Read-only continuity checks with an independent stdlib SHA-256 pass."""
from pathlib import Path
import os,json,hashlib,csv
from concurrent.futures import ThreadPoolExecutor
import clock7 as c
from clock7 import H,W,D,X,ROOT
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def get(p):return json.loads(p.read_bytes())
def main():
    assert __debug__ and not os.getenv('F7_SPACE')
    files={};interruptions=[]
    for k in ['memory','secondMemory','thirdMemory']:
        o=get(H/(k+'.json'))
        for path,h in o['partial'].items():
            f=(W/path).resolve()
            assert W in f.parents and files.setdefault(f,h)==h
        interruptions.append([k,len(o['partial']),digest(H/(k+'.json'))])
    with ThreadPoolExecutor(4)as workers:
        for h,v in zip(workers.map(digest,files),files.values(),strict=True):assert h==v
    group={}
    for n in ('extraOracle','varyingPrice','marginal','signalPrice','postPrice'):
        qty=len(list((W/n).glob('*.gz')))
        check=get(H/'jobs'/('check'+n+'.json'))
        expected={'extraOracle':(249,80),'varyingPrice':(189,96),'marginal':(114,48),'signalPrice':(45,64),'postPrice':(24,48)}
        assert qty==expected[n][0]and check['step']==1 and check['states']['samples']==qty*2*expected[n][1]
        group[n]=dict(probes=qty,**check['states'],seconds=check['ns']*1e-9)
    plan=get(D/'FROZEN.json')
    for path,h in plan['files'].items():assert digest(ROOT/path)==h,path
    original=get(H/'beforeProtection.json')
    assert hashlib.sha256(original['source'].encode()).hexdigest()==original['sha']
    for k in ('client','client2'):
        a=get(H/(k+'.json'))
        for f,h in a['verified'].items():assert digest(ROOT/f)==h
    assert digest(X/'replay7.py')==get(H/'client2.json')['source']
    j=H/'jobs'
    for n,total in [('tamperPlan',20),('tamperFast',12)]:
        jobs=get(j/(n+'.json'))['report']
        assert len(jobs)==len(set(v['test']for v in jobs))==total
        assert all(v['rejected']=='AssertionError'for v in jobs)
    hidden=list(csv.DictReader((D/'SWAPS.csv').open(encoding='utf8')))
    assert len(hidden)==231 and len(set((r['mode'],r['case'],r['ticket'])for r in hidden))==231
    assert all(int(r['diverge'])>=int(r['j'])+len(r['path'].split('.'))for r in hidden)
    assert len({(r['mode'],r['case'],r['digest'])for r in hidden})==77
    for k in ('final','cold','robust','crobust'):
        assert not (H/'failures'/k).exists()and not list((W/k).glob('*/*.incident'))
    states=[get(p)for p in sorted((H/'clock').glob('*.json'))]
    assert all(v['ac']==1 and v['free']>72000000000 and v['left']>0 for v in states)
    assert all(a['elapsed']<=b['elapsed']+.01 for a,b in zip(states,states[1:]))
    counts=dict(uniqueFiles=len(files),observations=interruptions,independent=group,
        hidden=len(hidden),tamper=32,preflight=digest(H/'failures/preflight.json'),clocks=len(states),
        minFree=min(v['free']for v in states),ac=1,measuredThrough=states[-1]['at'])
    f=D/'CUSTODY.json'
    if not f.exists():
        with f.open('x',encoding='utf8',newline='\n')as out:json.dump(counts,out,sort_keys=True,separators=(',',':'));out.write('\n')
    else:
        prior=get(f)
        assert all(prior[k]==v for k,v in counts.items()if k not in ('clocks','minFree','measuredThrough'))
    print(len(files),'files',len(states),'checkpoints',counts['minFree'],group)
if __name__=='__main__':main()
