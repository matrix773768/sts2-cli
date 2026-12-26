"""Descriptive, post-freeze paired references on authorized real starts.
Only the native prefix is restored. No changes to the online acceptance run."""
from batch5 import *
def path_name(k,domain):return J/f'realpw/{domain}/{k}.gz'
def trace(p,k,domain,name,z):
    assert z['verified']and z['verification']=='FULL'
    w=z['world'];tape=w['tape'];source=prefix(k,domain)
    for key in ['prior_turns','prior_exhaust','prior_skills']:source.pop(key,None)
    seq=p(**source,actions=tape)
    assert seq[0]['board']==real(k,domain)['board'] and [q['index']for q in seq[1:]]==tape
    assert w['por']['cap']==(192 if name=='P'else 2816)
    assert w['por']['counts'][0]==0 and w['status']in ['BattleVictory','Death']
    assert all(q['stats']['steps']<=w['por']['cap']for q in w['search_log'])
    assert seq[-1]['settled']==w['settled'][0]['hp']
    dead=int(not seq[-1]['settled'])
    assert dead==int(w['status']=='Death')
    return dict(hashes=[sha(raw(s))for s in seq],tape=tape,events=[q['paid']for q in seq[1:]],
        loss=sum(max(0,a-b)for q in seq[1:]for a,b in q['paid']),dead=dead)
def command(domain,limit=999):
    assert domain in ['dev','transfer']
    if domain=='transfer':assert (J/'coverage/expand-lock.json').exists()
    assert not os.environ.get('OPTIMAL_4')
    sys.path.insert(0,str(R/'experiments/combat-kernel-1'))
    import common25 as c,bench25 as bb
    c.K=c.DL=bb.K=J
    path=J/f'hosts/real-{domain}-{time.time_ns()}'
    c.prep(path,read(K2/'build/h2/meta.json')['binary'],dict(adapter='real-paired',domain=domain))
    c.boot(path);xp=c.xp
    cfgs=[bb.config(k,False)for k in ('P','RC')]
    assert cfgs==read(K/'lock.json')['confirmation_lock']['code_and_weights']['cfg']
    assert hashfile(J/'split.gz')==lockread()['initial']['donor_split_hash']
    m=split()
    pool=read(POOL/'map.gz')
    assert hashfile(POOL/'map.gz')==read(POOL/'done.json')['donors']
    p=Probe('g3')
    ranking=[r for r in panel()if m[r['world_key']]==domain]
    for ix,r in enumerate(ranking[:limit]):
        safe(15e9);k=int(r['rank'])
        if path_name(k,domain).exists():continue
        path1=J/f'coverage/{domain}/{k}.gz'
        if not path1.exists():continue
        x=pool[r['world_key']];u=c.bound(r,xp.getdata(x),x)
        assert u['hash']==read(path1)['prefix']and u['prefix']==prefix(k,domain)['prefix']
        out={};bills={}
        for key in (['P','W']if ix%2==0 else ['W','P']):
            z=c.battle(u,cfgs['PW'.index(key)])
            out[key]=z
            bills[key]=trace(p,k,domain,key,z)
        assert bills['P']['hashes'][0]==bills['W']['hashes'][0]
        store(path_name(k,domain),dict(rank=k,domain=domain,raw=out,receipts=bills,config=cfgs,at=now(),source=hashfile(path1)))
        print(k,[(a,b['loss'],b['dead'])for a,b in bills.items()],now(),flush=True)
    p.close()
def repeat(domain):
    p=Probe('g3');checks=[]
    m=split()
    for r in reversed(panel()):
        if m[r['world_key']]!=domain:continue
        k=int(r['rank']);q=path_name(k,domain)
        if not q.exists():continue
        v=read(q);assert v['source']==hashfile(J/f'coverage/{domain}/{k}.gz')
        for a in ['W','P']:assert trace(p,k,domain,a,v['raw'][a])==v['receipts'][a]
        checks.append([k,hashfile(q)])
    p.close();print(domain,len(checks),now());store(f'realpw/{domain}-repeat.json',dict(rows=checks,at=now(),code=hashfile(HOME/'realpw5.py')))
if __name__=='__main__':
    if sys.argv[1]=='go':command(sys.argv[2],*(int(x)for x in sys.argv[3:]))
    if sys.argv[1]=='repeat':repeat(sys.argv[2])
