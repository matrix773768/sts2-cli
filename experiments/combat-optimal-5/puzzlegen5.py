"""Double encounter. Bind the generated card after native disclosure."""
from blade5 import *
import blade5,signal5
def run(ver,tag,n):
    seq=iter(itertools.islice(masters('development'),2310,10800))
    p=Probe('g3');m=Machine(ver);rng=random.Random(413516)
    hits=Counter();errors=Counter();steps=0
    cards=real(30962)['deck'][11:]
    ctrl=dict(enc=IDS[1],upgrade=[3],add=[[c['kind'],c['level']]for c in cards],relics=['CentennialPuzzle','PaperPhrog','SparklingRouge'])
    for j in range(n):
        inp=prefix(30962)if j%47==0 else dict(seed=seed(next(seq),0,0),init=True,control=ctrl)
        try:
            out=handoff(p,m,inp,rng,j)
            steps+=len(out['events']);hits[str(out['offer'])]+=1
        except (ValueError,AssertionError,KeyError,IndexError,AttributeError)as exc:
            tb=traceback.extract_tb(exc.__traceback__)[-1]
            inner=exc.__traceback__
            while inner.tb_next and inner.tb_frame.f_code.co_name!='handoff':inner=inner.tb_next
            scope=inner.tb_frame.f_locals
            offer=scope.get('offer')
            name=f'30962/{offer}/{tb.name}/{tb.lineno}';errors[name]+=1
            out=dict(error=name,detail=str(exc)[:1800],line=tb.line,events=scope.get('logs',[]))
            if sum(errors.values())<=7:print(j,name,tb.line[:70],str(exc)[:100],flush=True)
        store(f'blade/{tag}/30962-{j:04}.gz',dict(inp=inp,out=out))
        if j%100==0:print(j,len(hits),sum(errors.values()),now(),flush=True)
    p.close();m.close()
    print(n,steps,len(hits),sum(errors.values()),errors.most_common(6),now(),flush=True)
    store(f'blade/{tag}.json',dict(ver=ver,tag=tag,count=n,actions=steps,hits=hits,bad=errors,at=now()))
if __name__=='__main__':
    if sys.argv[1]=='test':run(sys.argv[2],sys.argv[3],int(sys.argv[4]))
    if sys.argv[1]=='live':
        blade5.BLADE=[30962]
        blade5.policy(sys.argv[2],sys.argv[3])
