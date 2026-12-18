from observe import *
import observe
def setup():
    gc.disable()
    ref=read(Z/'build/events.json')['binary']
    observe.observer=subprocess.Popen([str(open_pin(ref))],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    Finalize(None,shutdown,exitpriority=30)
def collect(s,tape,groups):
    p=observe.observer
    p.stdin.write(packed(dict(seed=s,tape=tape))+b'\n');p.stdin.flush()
    r=orjson.loads(p.stdout.readline())
    assert 'failure' not in r and r['steps']==len(tape)
    actual={x['i']:x for x in r['rows']}
    result={}
    for j,history in groups:
        for x in history:
            y=actual[x['i']]
            assert all(x[k]==v for k,v in y.items()),(j,x['i'])
        result[j]=[[i-history[0]['i'],e] for i,e in r['events'] if history[0]['i']-1<=i<=history[-1]['i']]
    return result
def chunk(task):
    phase,i,ref=task;dest=Z/phase/'events'/f'{i:04}.json.gz'
    if dest.exists():return pin(dest)
    safe()
    q=obj(open_pin(ref));out={}
    if phase=='train':
        for s,f in obj(open_pin(q['raw']))['families'].items():
            tape=f['tape'][:max(b['end'] for b in f['battles'])+1]
            out.update(collect(int(s),tape,[(b['j'],q['rows'][str(b['j'])]) for b in f['battles']]))
    else:
        w=obj(open_pin(q['world']));e=obj(open_pin(w['entry']))
        for n,history in q['rows'].items():
            out.update(collect(q['seed'],e['prefix']+w['a'][n]['world']['tape'],[(n,history)]))
    return put(dest,dict(decisions=ref,events=out))
def main(phase):
    # The original run compared two passive passes. A new run only needs the final blind observer.
    path=Z/('historical.json' if phase=='train' else phase+'/decisions.json')
    refs=read(path if path.exists() else Z/phase/'routes.json')['refs']
    t=time.perf_counter();out=[]
    with ProcessPoolExecutor(5,initializer=setup) as pool:
        for i,r in enumerate(pool.map(chunk,[(phase,i,r) for i,r in enumerate(refs)]),1):
            out.append(r)
            if i in (1,len(refs)) or i%20==0:print(phase,i,round(time.perf_counter()-t,1),free(),flush=True)
    print(put(Z/phase/'events.json',dict(refs=out,wall=time.perf_counter()-t)),flush=True)
if __name__=='__main__':
    for phase in sys.argv[1:]:main(phase)
