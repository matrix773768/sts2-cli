"""Cold, fail-closed entry for the published evaluation-only profiles."""
from lab11 import *
from net11 import *
import copy
TOL=.0002
def restore(arm='KB',seed=110,source=None):
    assert arm in ('KA','KB','K0')and seed in (110,111,112)
    base=W/'local-only' if (W/'local-only'/'CONFIRM.json').exists() else D
    lock=read(base/'CONFIRM.json');assert lock['base']==BASE and lock['plan']['parent']==digest(base/'M.json')
    def verify_file(p):assert digest(p)==lock['inputs'][p.relative_to(ROOT).as_posix()]
    for p in [E/'public11.py',E/'net11.py']:verify_file(p)
    key=f'main_{arm}_{seed}';file=H/f'models/{key}.json';verify_file(file)
    rec=read(file)
    if source is not None:assert rec==source
    assert rec['key']==key and rec['arm']==arm and rec['file']==key+'.pt'
    verify_file(H/'models'/rec['file'])
    return Quotes(load(rec))
def cases():
    return [c['c'] for p in sorted((W/'native/N/dev').glob('*.gz'))[:22]for c in read(p)['rows'][0]['cuts']]
@torch.inference_mode()
def checks():
    torch.set_num_threads(1);torch.manual_seed(110);guard()
    b=cases();a=restore();rate=lambda obj,v:np.array(obj.prices(v,None,1))
    y=rate(a,b);s=rate(restore(),b[::-1])[::-1];solo=np.array([rate(restore_single,[q])[0] for q in b for restore_single in [Quotes(a.m)]])
    d=rate(Quotes(a.m),b+b)
    rollback=rate(a,b[::2]);reuse=rate(a,b);assert (y==reuse).all()and (y[::2]==rollback).all()
    err=max(np.max(abs(s-y)),np.max(abs(y-solo)),np.max(abs(d-np.tile(y,2))))
    assert err<TOL
    # Arbitrary *offline* extra questions cannot migrate into a later canonical batch.
    x,z,q=[torch.from_numpy(o) for o in pack(b)]
    main=a.m(x,z,q)[0];multi=a.m(x,z,q.flip(1))[0]
    r=a.m(x,z,q[:,:1]);qerr=float(abs(main-multi).max())*80
    assert torch.equal(a.m(x,z,q)[0],main) and qerr<TOL
    # Public sensitivity checks on synthetic perturbations of valid DEV C inputs. No action dispatch.
    origin=copy.deepcopy(next(u for u in b if len(u['bag'])>=2 and len(u['enemies'])>=2 and u['discard']))
    edits={}
    for k in ['top','cost','target','discard']:
        u=copy.deepcopy(origin)
        if k=='top':
            item=u['bag'][0];u['top'].append(item[0]);item[1]-=1
            if item[1]==0:u['bag'].pop(0)
        elif k=='cost':u['bag'][0][0]['cost']+=1
        elif k=='target':u['enemies'][0]['hp']-=2
        else:u['top'].append(u['discard'].pop())
        edits[k]=float(np.diff(rate(a,[origin,u]))[0])
        assert not np.array_equal(*pack([origin,u])[0]) and edits[k]!=0
    bad=read(H/'models/main_KB_110.json')
    def reject(fn):
        try:fn()
        except (KeyError,AssertionError,FileNotFoundError,RuntimeError):return True
        raise AssertionError('tamper accepted')
    neg=[reject(lambda:restore('Plan')),reject(lambda:restore(seed=104)),
         reject(lambda:restore('KA',source=bad)),reject(lambda:restore(source=dict(bad,sha='0'*64))),
         reject(lambda:load(dict(bad,file='missing11.pt'))),reject(lambda:rate(a,[dict(origin,phase='MonsterTurn')]))]
    for key in ['KB','KA','K0']:
        obj=restore(key);assert all(math.isfinite(t)for t in rate(obj,b))
    assert rate(a,[dict(origin,terminal=True,hp=0)])[0]==0
    out=dict(n=len(b),maxHP=float(err),maxOrder=qerr,tol=TOL,edits=edits,failedClosed=sum(neg),batches=dict(a.counts))
    print(out)
    log(H/'tests.json',out)
if __name__=='__main__':
    torch.set_num_threads(1)
    if len(sys.argv)>1:
        o=restore(sys.argv[1]);b=cases()[0]
        print('C',b['phase'],'current',b['hp'],'estimated settlement HP',o.prices([b],None,1)[0])
    else:checks()
