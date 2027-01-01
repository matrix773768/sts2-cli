"""Use short, freshly loaded hosts when a long sequence of development probes is interrupted."""
from hub7 import *
import pairs7
def save():
    files=list((W/'extraOracle').glob('*.gz'))+[p for p in (W/'varyingPrice').glob('*.gz')if int(p.stem)%2]
    assert len(files)==225+36
    log(H/'secondMemory.json',dict(at=pulse('memorySecond',True),unit='bytes',cause='hub5 physical RAM guard, no complete judgement lost',
        interruptions=[[5198,'extraOracle',225,3497705472,95947952128],[28212,'varyingPrice odd',36,3492995072,95956463616]],
        action='New short-lived workers, same samples, retain all complete pairs. Development, never used for final clocks.',
        partial={p.relative_to(W).as_posix():digest(p)for p in files}))
def chunk(name,part='0',parts='1',maximum='16'):
    args={'extraOracle':('extraPairs','cold1','C',13,80),'varyingPrice':('varying','replan1','Wave0_2_0_6',41,96)}
    k,binary,mode,family,no=args[name]
    group=pairs7.load(k)[int(part)::int(parts)]
    ready=[];todo=[]
    for o,r,b in group:
        i=o['index'];p=W/name/f'{i:04}.gz'
        if p.exists():
            z=get(p);assert z['o']==o and z['mode']==mode and len(z['samples'])==no and z['cfg'][1]==family
            ready.append(i)
        else:todo.append((o,r,b))
    assert sorted(ready+[o['index']for o,r,b in todo])==[o['index']for o,r,b in group]
    print(name,part,'done',len(ready),'remaining',len(todo),guard(),flush=True)
    if not todo:return
    rows=todo[:int(maximum)]
    i=rows[0][0]['index']
    pairs7.load=lambda _:rows
    def record(p,x):
        if p.parent==H/'jobs':p=p.with_name(f'{name}_from_{i}.json')
        log(p,x)
    pairs7.log=record
    pairs7.batch(name,binary,k,mode,family,no)
if __name__=='__main__':
    if sys.argv[1]=='save':save()
    else:chunk(*sys.argv[1:])
