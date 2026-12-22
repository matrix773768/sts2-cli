"""Read support and submit schedules; no access to test features or answers."""
from fork_setup import *
from exact_run import pack,word
def run(seq):
    feed=('\n'.join(pack(x,y)for x,y in seq)+'\n').encode()
    start=time.perf_counter()
    done=subprocess.run([APP],input=feed,capture_output=True,timeout=120,check=True,cwd=X/'tmp',creationflags=0x08000000)
    elapsed=time.perf_counter()-start
    lines=done.stdout.decode().strip().splitlines()
    assert not done.stderr and len(seq)+1==len(lines)
    cpu=lines.pop().split()
    assert cpu[0]=='cpu_ms'
    out=[]
    for w,(x,y)in zip(lines,seq):
        note,*tokens=w.split('|')
        used,both=map(int,note.split())
        assert used>=20775840 and both>0
        ev={}
        for method,s in zip(('full16','part16','full64','part64'),tokens,strict=True):
            k,n,u=s.split()
            k=int(k);n=int(n);level=int(method[4:])
            if k:
                assert 1<=k<=6 and len(u)==2*k-1 and n>0
                assert np.array_equal(word(u,x)[:level],y[:level])
            else:assert not n and u=='_' and method.startswith('part')
            ev[method]=[k,n,u]
        out.append(dict(comparisons=used,additional=both,result=ev))
    return dict(proposals=out,sec=elapsed,cpu_ms=float(cpu[1]),query=sha(feed))
def guard():
    assert left()>6600 and not Path('PAUSE').exists() and not Path('freeze.json').exists()
    safety()
def exhaustive():
    cfg=config()
    arg=get_np(Q/'issued.npz')
    feed=list(zip(arg['x'],arg['y']))
    receipts={}
    for i in range(0,len(feed),48):
        name=Q/f'chunk-{i}.gz'
        if not name.exists():
            guard()
            v=run(feed[i:i+48])
            put(name,v)
            print(now(),i,round(v['sec'],2),flush=True)
        receipts[i]=fh(name)
    print(put(Q/'all.json',dict(parts=receipts,source=fh('fork-lock.json'))))
def narrow():
    cfg=config()
    from inverse_fit import load
    from inverse_search import peel_batch
    from flat import seed_all
    arg=get_np(Q/'issued.npz')
    receipts={}
    for seed,wt in cfg['weights'].items():
        assert wt==fh(D/f'inverse-fit/extend/{seed}/32768.pt')
        guard()
        seed_all(int(seed))
        model=load('extend',int(seed),32768)
        for n in (16,64):
            key=f'model-{seed}-{n}'
            note=Q/(key+'.json');file=note.with_suffix('.npz')
            if not note.exists():
                t=time.perf_counter()
                path,hits,choices,best=peel_batch(model,arg['x'][:,:,:n],arg['y'][:,:n],9)
                sec=time.perf_counter()-t
                item=save_np(file,path=path,fit=(hits>0).any(1),candidates=choices,best=best)
                put(note,dict(digest=item,width=9,slots=17880,elapsed=sec,weights=wt))
                print(now(),seed,n,round(sec,2),flush=True)
            assert fh(file)==js(note)['digest']
            receipts[key]=fh(note)
        state('shape check','frozen numeric model',f'{seed} inference complete',None)
    print(put(Q/'models.json',dict(parts=receipts,source=fh('fork-lock.json'))))
if __name__=='__main__':
    assert sys.argv[1]in ('all','models')
    with job('fork-'+sys.argv[1]):
        (exhaustive if sys.argv[1]=='all' else narrow)()
