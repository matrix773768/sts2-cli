"""Read only RP12-approved natural K1 and development records. Never use extra K3 labels."""
from lab13b import *
import check12 as raw
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import csv,gc
ARCHIVE=JOB/'training/legacy.json.gz'
def sources():
    assert sha(OLD12/'closed.json')=='57d19c65a8782b5ea6fd7bab11d07b73f765a8a78e518bd92e81ee8b7bff424f'
    seal=read(OLD12/'closed.json')
    assert sha(OLD12/'inventory.json.gz')==seal['inventory']
    inv=fast(OLD12/'inventory.json.gz')
    def get(k):
        p=OLD12/k
        assert inv[k]==[p.stat().st_size,sha(p)]
        return fast(p)
    info=get('model/information.json.gz')
    assert info['labels']==47984 and raw.ROOT==OLD12
    members=TWELVE/'results/membership.json.gz'
    assert sha(members)==read(TWELVE/'results/manifest.json')[members.name]
    rows=fast(members)
    sets={'K1':info['arms']['Natural-Card'],'dev':info['dev']}
    tasks=[];included=[];gold=[]
    for phase,pool,n in [('K1','Natural-Card',1),('dev','dev',4)]:
        keep={r['id']:r for r in rows if r['pool']==pool}
        assert len(keep)==len(sets[phase])==(11996 if n==1 else 400) and set(keep)==set(sets[phase])
        b=get('batches/'+phase+'.json.gz')
        f=get('design/'+phase+'-questions.json.gz')
        second=get('second/'+phase+'.json.gz')
        assert b['complete'] and pin(OLD12/'batches'/f'{phase}.json.gz')==info['receipts'][phase]==second['source']
        assert b['lock']==pin(OLD12/'design'/f'{phase}-questions.json.gz') and f['policy']==POLICY13
        for q,t,r,a,s in zip(f['questions'],f['tasks'],b['refs'],b['audit'],second['results'],strict=True):
            if q['id'] not in keep:continue
            v=keep.pop(q['id'])
            assert q['tag']==('train' if n==1 else 'dev') and v['branch']=='natural'
            assert all(q[k]==v[k] for k in ('id','seed','enemy','input','act','floor','owner','line'))
            assert q['n']==t['n']==n and t['g']==phase and q['id']==t['id'] and t['enemy']==q['enemy']
            assert t['moves']==[[i] for i in range(4)] and sig(t)==a['task']
            u=raw.root(q['id'])
            assert q['digest']==sig(u) and u['keys']['input']==v['input']
            assert s[0] and len(s[0])==4*n and all(u['native'])
            included.append(dict(q=q,source='old' if n==1 else 'dev',receipt=r,task=a['task'],y=[v[0] for v in s[0]]))
            tasks.append((r,t,a));gold.append(s)
        assert not keep
    assert len(set(a['q']['input'] for a in included if a['source']=='old'))==11996
    return included,tasks,gold
def main(parallel):
    gate()
    t=time.time()
    gc.disable()
    included,tasks,gold=sources()
    print('eligible',len(tasks),round(time.time()-t),flush=True)
    idx=0
    with ProcessPoolExecutor(parallel) as pool:
        for results in pool.map(raw.chunk,[tasks[i:i+12] for i in range(0,len(tasks),12)]):
            assert results==gold[idx:idx+len(results)]
            idx+=len(results)
            if idx%600==0:
                gate()
                print('old check',idx,round(time.time()-t),flush=True)
    assert idx==len(tasks)
    out=dict(items=included,count=idx,battles=sum(len(s[0]) for s in gold),B=sum(s[1] for s in gold),
           C=sum(s[2] for s in gold),source=pin(OLD12/'model/information.json.gz'),wall=time.time()-t)
    assert out['battles']==47984+6400
    print(put5(ARCHIVE,out),out['wall'])
if __name__=='__main__':main(int(sys.argv[1]))
