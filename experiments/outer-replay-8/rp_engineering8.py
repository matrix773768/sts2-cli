"""Native boundaries, both protocols, old N and a timing-only preflight."""
from rp_query8 import *
from rp_native5 import fingerprint
import statistics
PROBER=None

def probe(seed,q):
    global PROBER
    if PROBER is None:
        PROBER=Proof(open_pin(read(JOB/ST8/'backend.json')['proof3']),False)
        Finalize(None,PROBER.close,exitpriority=5)
    x,=PROBER.check([p.full(seed,task='C',open=True,rp6_preflight=q,paired_audit=[])])
    return x['rp6']

def test(job):
    reg,i=job
    gate(500000000)
    e=ALL[reg][i]
    f=ENG/(e+'.json.gz')
    if f.exists():
        return fast(f)['summary']
    _,u,_=prior(SEVENTH/'engineering/sources.json.gz')[reg]
    t=dict(moves=[[0],[3]],enemy=e,tag='r8/engineering/'+reg)
    q,a=request(u,t,0,0,'N')
    errors=[]
    if i==0:
        for change in [dict(hp=999),dict(hp=0),dict(rp8='other'),dict(rp8=HIGH,hp=999),
                dict(rp8=HIGH,rp5_no_manual=False),dict(rp8=HIGH,rp7='none'),
                dict(rp8=HIGH,enc=ALL['Glory' if reg!='Glory' else 'Hive'][0])]:
            invalid=probe(u['seed'],q|change)
            assert invalid.get('rejected'),str(change)
            errors.append(invalid['rejected'])
    pairs=[]
    data=[]
    timings=[]
    for j in range(2):
        x=[]
        for h in ['N','H']:
            q,a=request(u,t,j,j,h)
            tic=perf_counter()
            launch=probe(u['seed'],q)
            dt=perf_counter()-tic
            assert 'rejected' not in launch,launch.get('rejected')
            block=play8(u,t,j,j,h)
            assert launch==block['proof']['entry']
            compact(u,t,block)
            x.append(block)
            timings.append(dict(h=h,prefix_wall=dt,play=block['play'],verify=block['verify'],
                wall=block['wall'],n=block['label']['n'],net=block['label']['net']))
        pairs.append(compare(*x))
        data.extend(x)
    # The BP/rollout/search streams and all step receipts have to survive the N rebuild.
    q,a=request(u,t,0,0,'N')
    original=run(worker(STAGE),u,q,a)
    audit(u,[0],q,a,original['proof'],original['offers'])
    def decisions(proof):
        return [[{**r,'samples':[{k:v for k,v in x.items() if k in
            ('key','actions','quote','status','verified','failure','first_c')} for x in r['samples']]}
            for r in proof['conditional_'+g]] for g in ('B','C')]
    for k in ('entry','actions','after','fight'):
        assert data[0]['proof'][k]==original['proof'][k],(e,k)
    assert decisions(data[0]['proof'])==decisions(original['proof']),e
    summary=dict(reg=reg,enemy=e,seed=u['seed'],negatives=errors,pairs=pairs,timings=timings,
        starts=[x['proof']['entry']['rp7']['roster'] for x in data[::2]])
    tic=perf_counter()
    r=put5(f,dict(summary=summary,t=t,data=data,baseline=original))
    print(e,'passed',flush=True)
    return summary

def main():
    gate(1000000000)
    meta=read(JOB/ST8/'backend.json')
    for k,v in [('live','source'),('proof','proof-source')]:
        assert meta[k]['output']==fingerprint(JOB/ST8/v)
        open_pin(meta[k]['binary'])
    rows=[(reg,j) for j in (0,3,1,4,2,5) for reg in ALL]
    st=perf_counter()
    with ProcessPoolExecutor(int(sys.argv[1])) as ex:
        a=list(ex.map(test,rows))
    assert len(a)==len({r['enemy'] for r in a})==24
    print('seconds',perf_counter()-st)
    print(put5(ENG/'accepted.json',dict(backend=pin(JOB/ST8/'backend.json'),rows=a,split=sha(PLAN),
        refs=[pin(ENG/(r['enemy']+'.json.gz')) for r in a])))
if __name__=='__main__':
    main()
