"""Controller service with no access to target numerical arrays, hidden exam or teacher code."""
from lab import *
import weak_vm as router
from inverse_domain import assemble
from api import LOOK
OUT=D/'compose';H=D/'tournament'
def order(expression,lut):
    if isinstance(expression,str):
        stack=[]
        for k in expression:
            if k in 'abcdefgh':stack.append(lut.index(ord(k)-97))
            else:
                b=stack.pop();a=stack.pop();stack.append(['+*-'.index(k),a,b])
        assert len(stack)==1
        return stack[0]
    def convert(v):return lut.index(v)if isinstance(v,int)else [v[0],convert(v[1]),convert(v[2])]
    return convert(expression)
def settings(cfg):
    return [(mode,rule,n)for mode in cfg['modes']for rule in (['short','learned'] if mode.isdigit()else ['short'])for n in cfg['doses']]
def imported(cfg,mode,rule,n,lut):
    z=H/mode
    assert cfg['modes'][mode]==fh(z/'done.json')
    meta=js(z/'done.json')
    params=[]
    if rule=='short':
        for j,sig in enumerate(meta['proof']):
            b=z/'final'/f'{48*j}.gz'
            assert fh(b)==sig
            params.extend([order(data['stages'][str(n)][2][0],lut)for data in unpack(b)['rows']])
    else:
        f=z/f'{n}.npz'
        assert meta['summary']==fh(z/'run.json')
        assert fh(f)==next(r['digest']for r in js(z/'run.json')['notes']if r['n']==n)
        params=[order(assemble(p),lut)for p in get_np(f)['warm']]
    assert len(params)==720
    return params
def predict(learner,q,s,lut):
    asks=[]
    def interaction(action):
        assert action==LOOK and not asks
        asks.append(action)
        return s
    code=router.generate(learner,q,interaction,lut)
    assert (code[0]==LOOK)==bool(asks)
    return code
def emit():
    cfg=js('composition-lock.json')
    assert all(fh(k)==v for k,v in cfg['source'].items())and all(fh(D/'weak'/k)==v for k,v in cfg['inputs'].items())
    assert cfg['allocation']==fh(OUT/'allocation.json')and cfg['questions']==fh(OUT/'questions.gz')
    mapping=js(OUT/'allocation.json');calls=unpack(OUT/'questions.gz')
    assert sorted(i for group in mapping for i in group)==list(range(720))
    base=router.weights(2);lut=router.layout()
    notes=[];before=sha(raw(base));initial=unpack(D/'weak/development.gz')
    # Check the exact same old programs before and after inserting slots on the last problem in each batch.
    old=[predict(base,q,w[0],lut)for z,q,w,y in initial]
    assert old==[z[1]for z in unpack(D/'weak/replay/all.gz')]
    assert 'lesson'not in sys.modules and 'compose_design'not in sys.modules
    for mode,rule,n in settings(cfg):
        key=f'{mode}-{rule}-{n}'
        params=imported(cfg,mode,rule,n,lut)
        outfile=OUT/'actions'/(key+'.gz')
        t=time.perf_counter();result=[];recent=-1
        for i,_,q,signal in calls:
            if i!=recent:
                assert i==recent+1
                keys=base['slots']|{str(31+j):params[k]for j,k in enumerate(mapping[i])}
                assert len(keys)==15
                m=dict(base,slots=keys);recent=i
            result.append(predict(m,q,signal,lut))
        sec=time.perf_counter()-t
        assert sha(raw(base))==before and old==[predict(m,q,w[0],lut)for z,q,w,y in initial]
        sig=put(outfile,dict(codes=result,models=params))
        notes.append(dict(mode=mode,rule=rule,n=n,actions=sig,seconds=sec,words=len(params),former=len(old),longest=max(map(len,result))))
        if n==64:print(now(),mode,rule,len(result),max(map(len,result)),flush=True)
        safety()
    print(put(OUT/'submitted.json',dict(lock=fh('composition-lock.json'),receipts=notes)))
if __name__=='__main__':
    with job('compose-submit'):emit()
