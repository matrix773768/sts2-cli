"""Full old supporting cohort. Do not use post-fight outcomes to identify a pair."""
from outer import *
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
import gc
PAIRS=(B,'Offering','CrimsonMantle')
def setup():
    global worker
    gc.disable()
    worker=subprocess.Popen([str(open_pin(read(Z/'build/synergy.json')['binary']))],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    Finalize(None,close,exitpriority=30)
def close():
    worker.stdin.close();worker.stdout.close();assert worker.wait(timeout=20)==0
def live(s,tape):
    worker.stdin.write(packed(dict(seed=int(s),tape=tape))+b'\n');worker.stdin.flush()
    out=orjson.loads(worker.stdout.readline());assert out['steps']==len(tape)
    return {q['i']:q for q in out['rows']},out['events']
def labels(r):
    h=[v[0] for v in r['hand']];legal={a:h[i] for a,i in r['cards']}
    return h,set(legal.values()),legal.get(r['raw'])
def part(task):
    i,ref=task;safe()
    path=Z/'combat'/f'{i:03}.json.gz'
    if path.exists():return pin(path)
    ev=fast(ref);orig=fast(ev['decisions']);chunk=fast(orig['raw'])
    data=[];active={};stats=Counter()
    for s,f in chunk['families'].items():
        evidence=None
        for b in f['battles']:
            deck={x[0] for x in b['deck']};q=str(b['j']);rs=orig['rows'][q]
            stats['C']+=len(b['cs']);stats[b['g']]+=1
            stats[A]+=A in deck;stats[B]+=B in deck
            rec=dict(seed=int(s),j=b['j'],start=b['start'],room=b['g'],a=A in deck,b=B in deck,pairs={})
            data.append(rec)
            if A not in deck or not set(PAIRS)&deck:continue
            hand=set();legal=set();plays=set();joint=False
            for r in rs:
                h,l,k=labels(r);hand.update(h);legal.update(l);plays.add(k);joint|=set(AB)<=l
            for other in PAIRS:
                if other not in deck:continue
                wanted={A,other}
                rec['pairs'][other]=dict(both=1,both_hand=int(wanted<=hand),both_legal=int(wanted<=legal),both_used=int(wanted<=plays))
            if B not in deck:continue
            if evidence==None:evidence=live(s,f['tape'][:max(x['end'] for x in f['battles'])+1])
            rows,events=evidence
            assert all(rows[r['i']]==r for r in rs)
            t0=b['start'];local=[[j-t0,ee] for j,ee in events if t0<=j<=b['end']]
            assert [j+t0 for j,ee in local for tick in ee if tick.startswith('C:')]==[x[0] for x in b['cs']]
            active[q]=dict(meta=b,events=local,card_events=ev['events'][q],rows=rs,joint=joint)
    return put(path,dict(source=ref,all=data,active=active,stats=stats))
def main():
    safe();source=OZ/'train/events.json'
    groups=read(source)['refs'];counts=Counter();items=[];files=[]
    with ProcessPoolExecutor(4,initializer=setup) as pool:
        for i,ref in enumerate(pool.map(part,enumerate(groups)),1):
            files.append(ref);v=fast(ref);counts.update(v['stats']);items.extend(v['all'])
            if i%25==0 or i==1:print(i,counts,free(),flush=True)
    assert len(items)==63096 and len({x['j'] for x in items})==63096 and len({x['seed'] for x in items})==38113
    assert counts==dict(C=246377,Boss=24628,Elite=38468,RuptureCard=1204,InfernoCard=13675)
    evidence=[]
    with (OLD/'results/partners.csv').open(encoding='utf8') as f:partner=list(csv.DictReader(f))
    with (OLD/'results/coverage.csv').open(encoding='utf8') as f:
        for r in csv.DictReader(f):
            if r['policy']=='train' and r['room']=='*' and r['id'] in AB:assert int(r['carry'])==counts[r['id']]
    for k in PAIRS:
        line,=[r for r in partner if r['policy']=='train' and {r['a'],r['b']}=={A,k}]
        op=dict(other=k)
        for label in ('both','both_hand','both_legal','both_used'):
            vals=[r['seed'] for r in items if r['pairs'].get(k,{}).get(label)]
            op[label]=len(vals);op[label+'_anc']=len(set(vals))
            assert int(line[label])==len(vals)
            if label+'_anc' in line:assert int(line[label+'_anc'])==len(set(vals))
        evidence.append(op)
    table('partners.csv',evidence)
    print(put(Z/'combat.json',dict(refs=files,source=pin(source),counts=counts,engine=pin(Z/'build/synergy.json'))))
if __name__=='__main__':main()
