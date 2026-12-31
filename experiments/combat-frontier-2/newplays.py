"""Run the public planners and historical P, recording primitive tapes for replay."""
from fresh import assign,pack
from duolive import *
import types,inspect
def boot():
    host=op.host
    assert Path(host.__file__).parent.name=='combat-optimal-4'
    base=op.K.parent.parent/E.name/'run01'
    assert not (base/'closed.json').exists()
    ready()
    source=inspect.getsource(host.boot)
    assert source.count('c.K=c.DL=bb.K=K')==1
    scope=dict(vars(host),private=base)
    exec(source.replace('c.K=c.DL=bb.K=K','c.K=c.DL=bb.K=private'),scope)
    scope['boot'](base/f'controls/p-{time.time_ns()}')
    scope['play']=types.FunctionType(host.play.__code__,scope)
    lock=op.read(op.K/'lock.json')['confirmation_lock']
    assert lock['code_and_weights']['native']==digest(op.native())
    assert lock['code_and_weights']['cfg'][0]==scope['bb'].config('P')
    return scope['play']
def run(arm,lane,total):
    play=boot() if arm=='P'else None
    stream=assign(arm,lane,total)
    with closing(op.Lab())as lab:
        for p,i,a,pairs in stream:
            start=time.perf_counter()
            values=[]
            actor=None
            if arm=='D':actor=Script(i,a,['D21','M21'])
            try:
                for s,n in pairs:
                    ready(False)
                    entries={}
                    for m in (['P']if arm=='P'else ['D21','M21']):
                        j=7 if i==7 else 19
                        assert n==op.seed(s,j,a)
                        if m=='P':
                            w,cost=play(n,'P')
                            assert w['world']==n and w['por']['cap']==192 and not w['por']['counts'][0]
                            v=op.slim(w)
                            tape=v['tape'];frames=lab(seed=n,init=True,actions=tape)
                            assert w['audit_root_public']['board']==frames[0]['board']
                            assert all(q['stats']['steps']<=192 for q in w['search_log'])
                            extra=dict(cost=cost,ref=v['raw_digest'])
                        else:
                            frames=physical(lab,j,a,n,actor,m)
                            tape=[x['index']for x in frames[1:]]
                            extra={}
                        ctr=collections.Counter()
                        g,paid,hist=op.replay(n,frames,ctr)
                        assert ctr['win']+ctr['death']==1
                        hp=frames[-1]['settled'] if ctr['win']else 0
                        if m=='P':assert v['end']==[(bool(ctr['win']),frames[-1]['settled'])]
                        entries[m]=dict(start=op.sha(op.raw(frames[0])),end=op.sha(op.raw(frames[-1])),
                            hp=hp,loss=paid,won=ctr['win'],tape=tape,root=op.rid(g),history=op.sha(op.raw(hist)),**extra)
                    values.append([s,n,entries])
                pack(p,values,start)
            finally:
                if actor:actor.close()
if __name__=='__main__':run(sys.argv[1],*map(int,sys.argv[2:]))
