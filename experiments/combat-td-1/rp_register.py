"""Ex ante world assignments; consume old completed OS1 domains for development forever."""
from night import *
from rp_pool12 import identity,old_domains
from act2_adapt_job import DOMAINS
REG=X/'design/partition.json.gz'
PARENT=X/'design/os1.json'
def register():
    gate()
    root=X.parents[1]
    q=[root/p/'design/partition.json' for p in ('outer-replay-12/night-v3','outer-replay-13b/main','outer-replay-15/main')]
    past,enc=old_domains()
    for n in (9,10,11):
        cfg=read(HERE.with_name(f'outer-replay-{n}')/'results/config.json')
        assert sig(past)==cfg['historical']['hash'] and sig(enc)==cfg['historical']['enc_hash']
        past+=cfg['canon']
    a,b,c=map(read,q)
    assert sig(past)==a['digest'] and sig(enc)==a['encoder_hash']
    prior=past+enc+a['canon']
    assert b['history']==sig(prior)
    prior+=b['canon']
    assert c['history']==sig(prior)
    prior+=c['canon']
    forbidden=set(obj(open_pin(c['registry']))['actors'])
    for v in c['slots'].values():
        for r in v['regions'].values():
            for e in r:
                for fold in e['folds']:forbidden.update(x[1] for x in fold['pairs'])
    act={n for part in read(L1/'result.json')['parts'] for n in part['seeds']}
    reserve=set(n for s,k in DOMAINS.values() for n in range(s,s+k))
    assert not reserve & act
    # Entire previously used A2 neighborhoods as well as exact source roles are unavailable to new draws.
    prior.extend(identity(n) for n in sorted(act|reserve))
    old={k:{v[k] for v in prior} for k in ('seed','canon','low32','master')}
    panel=read(OS1/'archive/inventory.json')['panels']
    os1=sorted({s for v in panel.values() for lo,n in [v['assigned']] for s in range(lo,lo+n)})
    assert len(os1)==19760
    reject=[];accepted={};fresh=[]
    def assign(n,role):
        v=identity(n)
        if n in forbidden or any(v[k] in old[k] for k in old):
            reject.append([role,n]);return False
        for key in old:old[key].add(v[key])
        if role!='OS1':fresh.append(v)
        return True
    accepted['OS1']=[n for n in os1 if assign(n,'OS1')]
    for j,(role,size) in enumerate([('engineering',64),('natural',2048),('diagnostic',1024),
                              ('reserved',4096),('probe',64),('paired',1024),('fresh',64000),('third',8192)]):
        base=1934000000+j*100000
        slots=accepted[role]=[]
        for s in sorted(range(base,base+size+256),key=lambda n:sig(['data1.20261218',role,n])):
            if assign(s,role):slots.append(s)
            if len(slots)==size:break
        assert len(slots)==size
    print({k:len(v) for k,v in accepted.items()},reject[:15],flush=True)
    return put(REG,dict(roles=accepted,canon=fresh,blocked=reject,act=sorted(act),prior=sig(prior),sources=list(map(pin,q)),
                    legacy=DOMAINS,rule='first validated occurrence; OS1 transferred permanently, except collisions; CTD natural, diagnostic, reserved sealed unexposed',
                    exclusions=len(prior),actors=len(forbidden),actor_hash=sig(sorted(forbidden)),at=now().isoformat(),
                    old_split='ACT2-1 prior unchanged, dev outside DATA. SHA256([data1.ancestor,seed])[:12] mod10==0 dev for new',
                    arms=['P0','P1-MC','P1-TD'],grade='production only; first training seed 22122001 per amendment',
                    new_confirm=False,first_seed=SEEDS[0],td=0.70,selector='min (balanced real MC dev RMSE,step) in 256..2560/256'))
def authority():
    source=OS1/'archive/inventory.json'
    assert pin(source) in read(OS1/'closed.json')['artifacts']
    assert sha(source)==sha(HERE.with_name('outer-search-1')/'results/archive/inventory.json')=='597225e6cc4ff6dadf068b28ace1f7815a9d98d76c660d0593f60ebd9f24a3d4'
    start=read(OS1/'start.json')
    assert start['policy']==sha(POLICY) and start['contract']==sha(REPO/'docs/outer-search-1-contract.md')
    for k,ref in start['engine'].items():
        if k!='built':open_pin(ref)
    for ref in [read(POLICY)['jb'],read(POLICY)['b40'],*read(POLICY)['outside'].values()]:
        assert sha(ASSET/ref['path'])==ref['sha256']
    return put(PARENT,dict(start=pin(OS1/'start.json'),inventory=pin(source),engine=start['engine'],
             policy=read(POLICY),schema='O96+MEK FULL B2-NBC. off=legacy using legacy bin. eval changes outside via collector.',
             split=pin(REG),retired='Permanently excluded from future confirmation including all inherited continuations',
             approval=pin(JOB/'amendment.json'),at=now().isoformat()))
if __name__=='__main__':
    if not REG.exists():print(register())
    print(authority())
