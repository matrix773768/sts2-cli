"""Choose an entire tier using cold verification and FULL pilot timing, then lock both panels."""
from assign import *
def main():
    safe();worlds=read(Z/'pilot/worlds.json');cold=read(Z/'pilot/verified.json')
    assert cold['stats']['full']==96 and worlds['counts']=={'FULL':96}
    pair={};check=[];twins=defaultdict(list)
    for f in worlds['refs']:
        x=load(f);t=x['assignment'];k=t['env']
        if t['arm'] in ('A','A0'):
            w=x['answer']['world']
            proof=dict(first=x['pre'],tape=w['tape'],settled=w['settled'],end=w['ov_end'],trace=x['trace'],
                bids=[(b['step'],b['quote'],b['applied']) for b in x['answer']['info']['b_receipts']])
            if k in pair:
                assert pair[k]==sig(proof),(k,t)
                check.append([k,t['room'],pair[k]])
            else:pair[k]=sig(proof)
        if t['trial']!=None:twins[k].append(t['battle'])
    assert len(pair)==len(check)==16 and len(twins)==4 and all(len(set(a))==2 for a in twins.values())
    meta=read(Z/'pilot.json');timing={};wall=cpu=peak=0.
    for j in (Z/'tasks').glob('*/jobs/*.json'):
        v=read(j)
        if v['args']==['pilot'] and v['module'] in ('rp_fight','rp_verify') and v['exit']==0:
            wall+=v['stop']-v['start'];cpu+=v['cpu'];peak=max(peak,v['peak_mb'])
            timing[v['module']]=pin(j)
    assert len(timing)==2
    t=worlds['times'];natives=(t['96']-t['6'])/90
    # Charge the entire initial cold job per panel plus its per-fight CPU
    # at just two effective cores (3 pilot, 5 main), with an 80 ms floor.
    readers=max(0.08,cold['stats']['cpu']/96/2)
    init=max(0,wall-natives*90)
    left=(STOP-now()).total_seconds();budget=free()-107000000000
    levels=[];chosen=None
    for n in (256,128,64):
        total=34*n+96
        seconds=1.25*(3*init+total*(natives+readers)+180)
        size=1.25*total*(worlds['size']/96+42000)+400000000
        levels.append(dict(n=n,upper=total,seconds=seconds,size=size))
        if chosen is None and seconds<left and size<budget:chosen=n
    print(wall,cpu,natives,readers,levels,left,flush=True)
    assert chosen
    n=chosen;seq=[];el=[]
    for i in range(n):
        seq.extend(block_tasks('one',i));el.extend(elite_tasks('elite',i))
    one=interleave(seq);elite=interleave(el);future=proposal(4*n)
    assert len(one)==n*15+96 and len(elite)==n*3
    ids={r['env'] for r in one}|{r['other'] for r in one if r['other']}
    assert len(ids)==4*n and not ids.intersection(u for r in future for u in r['pool'])
    assert not {t['group'] for t in seq}.intersection(r['group'] for r in future)
    h1={groups()[t['g']]['arms'][CODES[t['arm']]][0] for t in seq if t['arm'] in CODES}
    h2={groups()[r['g']]['arms']['open'][0] for r in future}
    assert len(h2)==4*n and h1.isdisjoint(h2)
    p1=stable(Z/'one.json',dict(tasks=stable(Z/'one-list.json.gz',one)))
    elites=stable(Z/'elite.json',dict(tasks=stable(Z/'elite-list.json.gz',elite)))
    design=dict(n=n,pairs=4*n,elite=n,batch=48,arms=list(ARMS),reserve=900,margin=1.25,
       upper=n*34+96,choices=levels,available=left,spare=budget,clock=now().isoformat(),base=pin(Z/'base.json'),
       rates=dict(cold=readers,production=natives,wall=wall,cpu=cpu,peak=peak,bytes=worlds['size']/96,jobs=timing),
       tests=meta['tests'],tags=meta['tags'],self_fill=check,dual=meta['duo'],pilot=pin(Z/'pilot/verified.json'),
       one=p1,elite_list=elites,two=stable(Z/'pools.json.gz',future),cuts=base()['cuts'],min_count=32,
       rule='Laplace p, h=2p(1-p), mix 20% q, common uniform and order, threshold 90% valid within Boss',
       bootstrap=10000,bootstrap_seed=26121871,primary='mixed result with both real C and FULL per allocated open',
       identities=pin(B/'active.json'),programs={name:sha(D1/name) for name in ('assign.py','bank.py','entrance.py','rp_fight.py','rp_verify.py','rp_allocate.py')})
    ref=put(Z/'lock.json',design)
    emit('lock.json',dict(lock=ref,**design));print(n,ref)
if __name__=='__main__':main()
