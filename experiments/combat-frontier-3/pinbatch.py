from lab3 import *
import exact3 as ex
from fractions import Fraction as F
decks=[0x11124,0x11125,0x11135,0x11136]
modes=dict(U=(0,0),F=(1,0),B=(1,1),D=(2,0))
exe=W/'pin/lab.exe'
def cases(deck):
    for hp in [33,42,51]:
        for z in [1,2,3]:
            for mode in modes:yield hp,z,mode
def run(deck):
    import gc
    for end in [9,10,12,14]:
        oracle=ex.Table(ex.tokens(deck),end)
        failed=0
        for hp,z,mode in cases(deck):
            p=W/'m'/f'{deck}-{hp}-{z}-{mode}.gz'
            if p.exists():continue
            guard();t=time.monotonic()
            raw=subprocess.check_output([exe,str(deck),str(hp),str(z),*map(str,modes[mode])])
            wall=time.monotonic()-t;t=time.monotonic()
            try:obj=oracle.score(raw,hp,z)
            except ArithmeticError as err:
                record(W/'m'/f'fail-{end}-{p.name}',dict(trace=raw.decode(),error=str(err)));failed+=1;continue
            obj.update(wall=wall,verify=time.monotonic()-t,end_depth=end,raw=raw.decode(),count=oracle.bound.cache_info().currsize)
            print(p.name,round(float(F(obj['R'])),5),round(wall,3),round(obj['verify'],2),obj['count'],flush=True)
            record(p,json.loads(json.dumps(obj)))
        oracle.bound.cache_clear();oracle.transition.cache_clear();oracle.belief.cache_clear();del oracle;gc.collect()
        if not failed:break
    assert not failed
if __name__=='__main__':
    if sys.argv[1]=='lock':lock('PIN-LOCK',dict(decks=decks,modes=modes),[exe,D/'PIN.md'])
    else:
        for ix in sys.argv[1:]:run(decks[int(ix)])
