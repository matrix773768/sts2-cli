"""Prediction service. Reads only released calls, training support and frozen models. No scores."""
from exam_spec import *
from adapt import neural_adapt
from fit import loaded,seed_all
from factor import Controller,invert,expand,ROLE
from functools import lru_cache
class Bound(Controller):
    @lru_cache(maxsize=1024)
    def lookup(self,ctrl,s):
        return self.skeleton((-1,-1,-1,*ctrl),s)
    def generate(self,qs,signals):
        out=[]
        for q,s in zip(qs,signals):
            t=self.lookup(q[3:],s)
            c=expand(self.keys,q,t)
            if t[:1]==(LOOK,) and c[:1]!=(LOOK,):c=(LOOK,)+c
            out.append(c)
        return out
    def updated(self,support):
        # No future problems, new-name formulas, role-specific opcode lists or labels from queries.
        m=Bound(self.model)
        counts=defaultdict(Counter)
        for q,bit,c in support:
            t=m.skeleton(q,bit)
            missing=[a for a in q[:3] if a>=0 and a not in m.keys]
            if len(missing)!=1:continue
            k=missing[0];marker=ROLE[q[:3].index(k)]
            frame=expand(dict(m.keys)|{k:(marker,)},q,t)
            if marker in frame:
                word=invert(c,frame,marker)
                if word:counts[k][word]+=1
        for k,v in counts.items():m.keys[k]=v.most_common(1)[0][0]
        return m,dict(steps=0,presentations=len(support),labels=sum(len(c)for q,s,c in support))
def loadbase(arm,s,step,cfg):
    if arm=='flat':
        f=D/'learn/flat'/str(s)/(str(step)+'.pt')
        if 'weights' in cfg:assert fh(f)==cfg['weights'][f.relative_to(D).as_posix()]
        return loaded('flat',s,step)
    cap={'bind':0,'bind96':32}[arm]
    f=D/'bind'/str(cap)/str(s)/('%05d.json'%step)
    if 'weights' in cfg:assert fh(f)==cfg['weights'][f.relative_to(D).as_posix()]
    info=js(f)
    assert info['weights']==sha(raw(info['model']))
    return Bound(info['model'])
def unit(net,arm,examples,style):
    if arm=='flat':return neural_adapt(net,examples,style)
    return net.updated(examples)
def serve(live,replica):
    h,cfg=run_id(live)
    if live:assert not Path('revealed.json').exists()
    check()
    selection=js('candidate-lock.json')
    assert all(fh(k)==v for k,v in selection['files'].items())
    payload=js(h/'sent.json')
    def get(k):
        f=h/(k+'.gz')
        assert fh(f)==payload[k]
        return unpack(f)
    assert 'lesson' not in sys.modules and 'keeper' not in sys.modules
    main=[(Question(*q),s)for q,s in get('questions')]
    checks={};nrows=0;started=time.time()
    for arm,s,step in loops(cfg):
        seed_all(s)
        net=None
        for name in tests(cfg,step):
            if replica and not cold(cfg,step,name):continue
            dest=code_path(h,arm,s,step,name)
            receipt=dest.with_suffix('.sha')
            if not replica and receipt.exists():
                assert fh(dest)==receipt.read_text()
                checks[dest.relative_to(h).as_posix()]=fh(dest)
                nrows+=len(unpack(dest)['code'])
                continue
            if net is None:net=loadbase(arm,s,step,cfg)
            t=time.perf_counter();u=net
            meter=dict(steps=0,presentations=0,labels=0)
            if name=='general':
                calls=main
            else:
                word,n=name[1:].split('-')
                demo=[(Question(*q),bit,tuple(c))for q,bit,c in get('train'+word)[:int(n)]]
                u,meter=unit(net,arm,demo,selection['flat_adapt'])
                calls=[(Question(*q),bit)for q,bit in get('challenge'+word)]
            prep=time.perf_counter()-t
            codes,physical=predict(u.generate,calls)
            assert 'lesson' not in sys.modules
            v=dict(arm=arm,s=s,step=step,name=name,physical=physical,meter=meter,code=codes)
            if replica:
                origin=unpack(dest)
                assert {k:origin[k] for k in v}==json.loads(raw(v))
            elif not dest.exists():
                put(dest,dict(**v,elapsed=time.perf_counter()-t,setup=prep))
            else:assert unpack(dest)['code']==json.loads(raw(codes))
            digest=fh(dest)
            if not replica:put(receipt,digest)
            else:assert receipt.read_text()==digest
            checks[dest.relative_to(h).as_posix()]=digest
            nrows+=len(codes)
        Bound.lookup.cache_clear()
        if live and net is not None:
            state('cold replay' if replica else 'frozen inference',arm,f'{s} step {step} done, rerun guarded entry',None)
            assert not Path('PAUSE').exists() and left()>1400
    put(h/('cold.json'if replica else 'predictions.json'),dict(rows=nrows,files=checks))
    print('replica' if replica else 'emit',len(checks),nrows,round(time.time()-started,2))
if __name__=='__main__':
    assert sys.argv[1]in ('dress','live') and sys.argv[2]in ('emit','repeat')
    with job('respond-'+sys.argv[1]+'-'+sys.argv[2]):serve(sys.argv[1]=='live',sys.argv[2]=='repeat')
