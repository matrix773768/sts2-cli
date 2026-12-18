"""Score an immutable, public-only request offline. Never pass the identity or actual decision to the scorer."""
from outer import *
from concurrent.futures import ProcessPoolExecutor
import gc
def setup():
    global model,learning
    sys.path.insert(0,str(REPO/'engine/ActOneScale'))
    from train_scale import model_from,learning,assets,torch
    torch.set_num_threads(1)
    frozen=read(REPO/'experiments/m1-rep-11d/model-index.json')['frozen_best']
    assert frozen['step']==32000 and frozen['sha256']=='3afdca54c4878526c1de49837b65c9bd26488da87c60c3b9be0334b48f11089e'
    model=model_from(assets.verify(frozen),'cpu')
    gc.disable()
def predict(query):
    assert set(query)=={'states','cards','maps'}
    fam=learning.Family(query['cards'],query['maps'])
    states=[fam.state(s) for s in query['states']];fam.finish()
    return learning.probability(model,[(fam,s) for s in states],'cpu').reshape(-1).tolist()
def part(arg):
    phase,i=arg
    path=Z/phase/'tapes'/f'{i:04}.json.gz'
    while not path.exists():
        safe();time.sleep(2)
    safe()
    out=Z/phase/'scores'/f'{i:04}.json.gz'
    if out.exists():return pin(out)
    rows=[];wrong=0
    for r in fast(pin(path))['rows']:
        for q in r.get('outside',[]):
            if 'query' not in q or q['raw'] not in q['physical']:continue
            scores=predict(q['query']);assert len(scores)==len(q['physical']) and all(0<=x<=1 for x in scores)
            selected=q['physical'][int(np.argmax(scores))]
            if selected!=q['raw']:wrong+=1
            rows.append([r['seed'],q['i'],q['physical'],scores,selected])
    return put(out,dict(source=pin(path),rows=rows,wrong=wrong))
def main(phase):
    n=len(read(Z/'pilot/tapes.json')['refs']) if phase=='pilot' else len(obj(Z/'register.json.gz')['groups'])
    start=time.perf_counter();refs=[];errors=count=0
    with ProcessPoolExecutor(1 if phase=='pilot' else 3,initializer=setup) as pool:
        for i,ref in enumerate(pool.map(part,[(phase,i) for i in range(n)]),1):
            r=fast(ref);errors+=r['wrong'];count+=len(r['rows']);refs.append(ref)
            if i==1 or i%20==0 or i==n:print(i,count,errors,round(time.perf_counter()-start,1),free(),flush=True)
    print(put(Z/phase/'scores.json',dict(refs=refs,n=count,wrong=errors,model=read(REPO/'experiments/m1-rep-11d/model-index.json')['frozen_best'])))
if __name__=='__main__':main(sys.argv[1])
