"""Capture the pre-action public menu, bind the physical tape and prove the terminal snapshot."""
from outer import *
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
import gc
def setup():
    global worker
    gc.disable()
    worker=subprocess.Popen([str(open_pin(read(Z/'build/ready.json')['binary']))],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    Finalize(None,close,exitpriority=30)
def close():
    worker.stdin.close();worker.stdout.close();assert worker.wait(timeout=20)==0
def observe(r):
    seed=r['seed'];tape=r['tape']
    if not tape:return dict(seed=seed,status=r['status'],failure=r.get('reason','no_tape'))
    worker.stdin.write(packed(dict(seed=seed,tape=tape))+b'\n');worker.stdin.flush()
    x=orjson.loads(worker.stdout.readline())
    if 'failure' not in x:
        differences=[];end=x['end']
        if x['fp']!=r['fp'] or x['steps']!=len(tape):differences.append('fingerprint')
        if r['end']!=None:differences.extend(k for k in set(end)|set(r['end']) if end.get(k)!=r['end'].get(k))
        if x['death']!=(r['status']=='Death'):differences.append('death')
        if any(tape[q['i']]!=q['raw'] or q['raw']==q['mask'] for q in x['outside']):differences.append('menu')
        if r['status'] in ('Boss2Clear','Death'):
            ix=[a[:2] for a in r['room']]
            if [[t,g] for t,act,fl,g,enc,boss,hp in x['fights'] if act==2]!=ix:differences.append('room')
        if differences:x['failure']=sorted(differences)
    if 'failure' in x:
        print('mismatch',anon(seed),x['failure'],flush=True)
        if r['status'] not in ('ActionLimit','error'):raise ValueError((anon(seed),x['failure']))
    x['end_hash']=sig(x.pop('end',{}))
    x.update(seed=seed,status=r['status'])
    return x
def part(task):
    phase,num,ref,sel=task;safe()
    path=Z/phase/'tapes'/f'{num:04}.json.gz'
    if path.exists():
        item=obj(path);assert item['input']==ref and [r['seed'] for r in item['rows']]==sel
        return pin(path)
    local={r['seed']:r for r in fast(ref)['rows']}
    start=time.perf_counter();rows=[]
    for s in sel:
        if len(rows)%24==0:safe()
        rows.append(observe(local[s]))
    return put(path,dict(input=ref,rows=rows,wall=time.perf_counter()-start))
def main(phase):
    reg=obj(Z/'register.json.gz')
    if phase=='pilot':
        pilot=reg['pilot'];ref=stable(Z/'pilot/lock.json',dict(ids=pilot,hash=sig(pilot),source=pin(Z/'register.json.gz')))
        tmp=stable(Z/'pilot/inputs.json.gz',dict(rows=[r for a in reg['groups'] for r in fast(a)['rows'] if r['seed'] in pilot]))
        tasks=[(phase,i//8,tmp,pilot[i:i+8]) for i in range(0,len(pilot),8)]
    else:
        assert phase=='main'
        ref=pin(Z/'scale.json');lock=read(open_pin(ref));names=reg['ordered'][:lock['n']]
        assert sig(names)==lock['hash']
        grouped=defaultdict(list)
        for s in names:grouped[reg['owner'][str(s)]].append(s)
        tasks=[(phase,i,reg['groups'][i],v) for i,v in sorted(grouped.items())]
    start=time.perf_counter();refs=[];moments={}
    with ProcessPoolExecutor(6,initializer=setup) as pool:
        for i,r in enumerate(pool.map(part,tasks),1):
            refs.append(r)
            if i<=2 or i%8==0 or i==len(tasks):
                moments[i]=time.perf_counter()-start
                print(phase,i,len(tasks),round(moments[i],2),free(),flush=True)
    print(put(Z/phase/'tapes.json',dict(refs=refs,plan=ref,times=moments,seconds=time.perf_counter()-start,
         workers=6,bytes=sum(x['bytes'] for x in refs))))
if __name__=='__main__':main(sys.argv[1])
