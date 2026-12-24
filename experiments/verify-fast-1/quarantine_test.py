"""Replay one in-memory corrupt sampled block through the real coordinator. No production dispatch."""
from common import *
import records,gate,vf_bench as bench
from concurrent.futures import Future
class Replay:
    def __init__(self,d,damage):self.d=d;self.damage=damage
    def submit(self,fn,args):
        p,task,mode,version,diag=args
        assert fn is records.produce and not diag
        k=gate.token(task)
        b=read(self.d/'TRAIN/block.json')
        audit=p.name=='audit'
        r,=[x for x in b['audits' if audit else 'rows'] if x['task']==task]
        x=read(self.d/'TRAIN'/p.name/r['ref']['path'])
        x['version']=version
        if audit and self.damage:
            # Change the pricing witness after a valid envelope has been decoded. Re-sign the
            # toy envelope, so rejection must depend on comparison, not on a checksum failure.
            x['items'][0]['identity']['pricing']='f'*64
        f=p/r['ref']['path']
        for filename,h,size in x['raw']:
            src=(self.d/'TRAIN'/p.name/r['ref']['path']).parent/filename
            put(f.parent/filename,read(src) if src.suffix=='.gz' else src.read_bytes(),level=2)
        put(f,x)
        u=Future();u.set_result(dict(r,ref=bind(f,p)))
        return u
def exercise(root,pilot):
    d=T/pilot/'b0'
    info={}
    for bad in [True,False]:
        trial=root/('error' if bad else 'restored')
        v=sig([str(trial),'fixture'])
        for name in ['issued','audit']:put(trial/(name+'.json'),read(d/(name+'.json')))
        dest=trial/'TRAIN'
        try:
            bench.block(Replay(d,bad),dest,v,'TRAIN',2)
        except AssertionError:
            assert bad and (dest/'ISOLATED.json').exists() and not (dest/'release.json').exists()
            assert 'rec.compare' in read(dest/'ISOLATED.json')['reason']
            try:gate.clear(v)
            except AssertionError:pass
            else:raise AssertionError('version not quarantined')
            info['failed']=fh(dest/'ISOLATED.json')
        else:
            assert not bad and gate.admit(dest,v,'TRAIN','benchmark')
            info['replayed']=fh(dest/'release.json')
    return info
if __name__=='__main__':
    # Standalone negative fixture only; use process CPU outside the job.
    bench.job.accounting=time.process_time
    root=HOME/'regression'/sys.argv[1]
    assert root.parent.resolve()==(HOME/'regression').resolve() and not root.exists()
    put(root/'passed.json',{k:exercise(root/k,k) for k in ('pilotF4',)})
