"""Read every production block after atomic publication. No additional battles and no training."""
from rp_batch7 import *
AUDIT=JOB/'audit'
import zlib

def verify(job):
    t,ref=job
    dest,rec=locations(t)
    assert open_pin(ref)==rec
    d=fast(rec)
    assert d['t']==t and open_pin(d['payload'])==dest
    raw=fast(dest)
    assert config(t)==raw['cfg'] and d['config']==sig(raw['cfg'])
    u=problem(t['id'])
    pairs=itertools.product(range(len(t['moves'])),range(t['n']))
    n=Counter()
    for (i,k),v,x in zip(pairs,raw['records'],d['rows'],strict=True):
        moves=t['moves'][i]
        q,a=makeq(u,moves,t['enemy'],t['hp'],raw['cfg']['domain'],k)
        label=audit(u,moves,q,a,v['proof'],v['offers'])
        assert v['proof']['query']==q
        assert label==v['label']
        assert v['k']==k and v['action']==i
        assert x==dict(k=k,a=i,**label,play=v['play'],verify=v['verify'],proof=sig(v['proof']))
        assert label['start']>0 and label['net']==label['start']-label['end']
        assert label['start']<=u['start']['max'] and label['won']==int(label['end']>0)
        assert label['key']==str(q['key']) and label['actor']==a
        assert v['proof']['fight']['after']==v['proof']['actual_proof']['after']
        # A source can hold both revivals. Count observed charges spent, without inferring play direction.
        pre=v['proof']['entry']['entered']
        post=v['proof']['after']
        def charge(s):
            return int(any(k=='LizardTail' and n==0 and active for k,n,active in s['native_counters']))+s['potions'].count('FairyInABottle')
        changed=charge(pre)>charge(post)
        c=label['counts']
        board=v['proof']['entry']['initial']['board']
        n.update(fights=1,actions=label['n'],transitions=c.get('transitions',0),
            b=c.get('b_verified',0),c=c.get('c_verified',0),wins=label['won'],net_heal=int(label['net']<0),
            revive=int(changed),revived_win=int(changed and label['won']),opened_hp_change=int(label['opened']!=label['start']),
            changed_energy=int(board.get('max_energy',3)!=3),progress_known=int(label['z'] is not None))
    return (sig(t),n)

def phase(name,workers):
    f=PH/name
    lock=fast(f/'closed.json.gz')
    assert lock['complete']
    tasks=fast(open_pin(lock['plan']))['tasks']
    pending=lock.get('missing',{})
    assert len(tasks)==len(lock['refs'])+len(pending)
    assert not set(lock['refs']).intersection(pending)
    for t in tasks:
        if sig(t) in pending:
            d=fast(open_pin(pending[sig(t)]))
            assert config(t)==d['cfg'] and 'assertion failed: ended' in d['error']
            assert t['role'] in ('held','late') and not has(t)
    tasks=[t for t in tasks if sig(t) not in pending]
    assert len(tasks)==len(lock['refs'])==len(list((DATA/name).glob('*/*.receipt')))
    out=AUDIT/(name+'.json.gz')
    if out.exists():
        assert fast(out)['lock']==pin(f/'closed.json.gz')
        return
    jobs=[(t,lock['refs'][sig(t)]) for t in tasks]
    tot=Counter()
    rec={}
    print('audit',name,len(jobs),flush=True)
    it=map(verify,jobs) if workers is None else workers.map(verify,jobs,chunksize=8)
    for i,(key,c) in enumerate(it,1):
        assert key not in rec
        rec[key]=dict(c)
        tot.update(c)
        if i%400==0:
            gate(100000000)
            print(i,tot['fights'],flush=True)
    assert tot['fights']==sum(t['n']*len(t['moves']) for t in tasks)
    print(tot,put5(out,dict(at=now().isoformat(),lock=pin(f/'closed.json.gz'),summary=dict(tot),blocks=rec)),flush=True)

if __name__=='__main__':
    n=int(sys.argv[1])
    if n==1:
        for name in sys.argv[2:]:
            phase(name,None)
    else:
        with ProcessPoolExecutor(n) as pool:
            for name in sys.argv[2:]:
                phase(name,pool)
