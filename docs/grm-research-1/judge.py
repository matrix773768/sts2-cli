"""Exclusive scoring worker. Does not import torch, learner packages or optimizers."""
from keeper import *
from cpu import run,Meter
def execute(h,cfg,arm,s,step,name,rows,proof):
    f=code_path(h,arm,s,step,name)
    assert fh(f)==proof[f.relative_to(h).as_posix()]==f.with_suffix('.sha').read_text()
    v=unpack(f)
    assert [v[k]for k in ('arm','s','step','name')]==[arm,s,step,name]
    assert len(rows)==len(v['code'])
    assert v['meter']['steps']<=64 and v['meter']['presentations']<=1024
    out=h/'scored'/f.relative_to(h/'output').with_suffix('.npz')
    who=out.with_suffix('.sha')
    if who.exists():
        assert who.read_text()==fh(out)
        return out,fh(out)
    m=np.array([run(code,w)for code,(_,_,q,w,y)in zip(v['code'],rows)],np.int64)
    y=np.array([y for k,i,q,w,y in rows],np.int64)
    correct=(m[:,0]==y)&(m[:,1]==0)
    if not out.exists():save_np(out,m=m,truth=y,hit=correct)
    else:
        z=get_np(out);assert np.array_equal(z['m'],m)and np.array_equal(z['truth'],y)
    put(who,fh(out))
    return out,fh(out)
def score(live):
    check();h,cfg=run_id(live)
    if live:assert not Path('revealed.json').exists()
    assert 'torch' not in sys.modules
    proof=js(h/'predictions.json')['files']
    cold_run=js(h/'cold.json')['files']
    assert all(proof[p]==v for p,v in cold_run.items())
    z=bank(live);rows=general(z)
    adapt={w:wordset(z,w)for w in cfg['words']}
    files={};n=0
    for arm,s,step in loops(cfg):
        for name in tests(cfg,step):
            u=rows if name=='general' else adapt[name[1:].split('-')[0]]
            p,d=execute(h,cfg,arm,s,step,name,u,proof)
            files[p.relative_to(h).as_posix()]=d
            n+=len(u)
        if live:
            state('verification',arm,f'scoring {step} of {s}',None)
            assert left()>1100
    assert n==js(h/'predictions.json')['rows']
    put(h/'scores.json',dict(files=files,rows=n,columns=Meter._fields))
    print('completed',n,len(files))
if __name__=='__main__':
    assert sys.argv[1]in ('live','dress')
    with job('judge-'+sys.argv[1]):score(sys.argv[1]=='live')
