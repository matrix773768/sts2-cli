"""Match independent raw-reader recoveries to every published coordinate. Cold replay optional."""
from lab15 import *
import check15,verify15,numpy as np,gc
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from itertools import product
from queue15 import done,files

def reconstitute(chunk):
    gc.disable()
    return [check15.read_one(q) for q in chunk]
def chunks(arr):
    for i in range(0,len(arr),12):yield arr[i:i+12]
def check_labels(phase,cold):
    gate(0,False)
    rec=check15.load('batches/'+phase+'.json.gz')
    design=check15.load(rec['lock'])
    items=rec['items'];tasks=design['tasks']
    assert len(tasks)>=len(items)
    if cold:
        args=[(v['ref'],tasks[j],v['audit']) for j,v in enumerate(items)]
        with ProcessPoolExecutor(4) as pool:
            raw=[y for x in pool.map(reconstitute,chunks(args)) for y in x]
    else:
        raw=[v['obs'] for v in items]
    observed={};numbers=Counter();retries=0
    for j,(v,a) in enumerate(zip(items,raw,strict=True)):
        task=tasks[j];assert a==v['obs'] and v['audit']['task']==check15.digest(task)
        retries+=len(v['retries'])
        letter=task['tag'].split('/')[-2]
        assert letter in ('A','B')
        if a[0] is None:
            numbers['incomplete_tasks']+=1
            continue
        numbers.update(battles=len(a[0]),B=a[1],C=a[2])
        for ord0,moves in enumerate(task['moves']):
            path=int(''.join(map(str,moves)),4)
            for k in range(4):
                address=(task['seed'],task['enemy'],letter,path,k)
                assert address not in observed
                observed[address]=a[0][ord0*4+k]
    for k in ('B','C','battles'):assert numbers[k]==rec['metrics']['total'][k]
    print('independent proof tuples',phase,numbers,elapsed(),flush=True)
    if phase=='confirm':
        index=verify15.js(RES/'proofs.json.gz')
        assert index['questions']==rec['lock'] and index['batch']==pin(done(phase))
        assert design==verify15.js(RES/'questions.json.gz')
        for row,v in zip(index['items'],items,strict=True):
            assert row['receipt']==v['ref']['sha256'] and row['task']==v['audit']['task']
            if 'digest' in v['audit']:assert row['digest']==v['audit']['digest']
        for tag in ('T','F'):
            meta=verify15.js(RES/(tag+'-inputs.json.gz'))
            by_seed={r['seed']:r for r in design['worlds'] if r['tag']==tag}
            with np.load(RES/(tag+'.npz'),allow_pickle=False) as x:pack={k:x[k] for k in x}
            for i,(world,short) in enumerate(zip(pack['world'],meta,strict=True)):
                q=by_seed[int(world)]
                root=check15.root(q['id'])
                assert check15.digest(root)==q['input']==short['input']
                assert short['seed']==world and short['start']==root['start'] and short['target']==root['target']
                for r,m in zip(short['rewards'],root['menus'],strict=True):
                    assert r['offers']==m['offers'] and r['stored']==[t['stored'] for t in m['options']]
                with np.load(open_pin(q['prediction']),allow_pickle=False) as frozen:
                    for name in ['pred','path']:assert np.array_equal(pack[name][i],frozen[name])
                for e,b,p,k in np.argwhere(pack['dead'][i]>=0):
                    key=(world,pack['enemy'][i,e],'AB'[b],p,k)
                    assert observed.pop(key)==[pack['loss'][i,e,b,p,k],pack['dead'][i,e,b,p,k]]
        assert not observed
    return dict(counts=numbers,retries=retries,reader=sha(HOME/'check15.py'),cold=cold,sha=sha(done(phase)))
def run(phase,mode):
    t=time.perf_counter()
    cold=mode=='cold'
    verify15.sentinel()
    result=check_labels(phase,cold)
    if phase=='confirm':
        report=verify15.verify()
        report.update(script=sha(HOME/'rp_verify15.py'),proof=result,elapsed_s=time.perf_counter()-t,
           at=now().isoformat(),sentinels=30,weights=sha(RES/'weights.csv'))
        print(report['F'],report['T'],flush=True)
        emit('recalculation.json',report)
if __name__=='__main__':run(*sys.argv[1:])
