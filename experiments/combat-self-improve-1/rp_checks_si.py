"""Independent cold process. Verify assignments, replay receipts, deployment identities and total work."""
from rp_stats_si import *
from rp_trip_si import versions as assigned
from rp_lock_si import jobs
from rp_review_si import identities,independent
from rp_roots_si import order
import si1_budget,arena,recompute_si
def table(n):
    with (L/n).open(encoding='utf8') as f:return list(csv.DictReader(f))
def rollout(role):
    p=Z/role;v=obj(p/'verified.json.gz')
    x=load(v['source']);assert v['source']==pin(p/'trips.json.gz')
    expected=assigned(role) if role in ['whole','demo'] else {}
    assert v['hashes']==identities(expected)
    assert x['n']==len(v['rows'])
    count=Counter();bad=Counter();cpu=0.
    domains=ids()[role]
    for seed,r,(s,pkt,options,ok) in zip(domains[:x['n']],v['rows'],x['parents'],strict=True):
        assert r['seed']==s==seed
        if not ok:
            assert 'issue' in r and not options
            count['unresolved']+=1;continue
        assert r['cold']['raw']==pkt and r['cold']['seed']==seed
        assert {q['name'] for q in r['cold']['ok']}==set(expected or ['P0'])
        cpu+=r['cpu'];count['truncated']+=int('truncated' in r)
        for q in r['cold']['ok']:
            count.update(runs=1,battles=q['battles'],nested=q['proofs'])
            bad.update(q['fallbacks'])
    return dict(ok=count,unsubmitted=bad,raw=pin(p/'trips.json.gz'),proof=pin(p/'verified.json.gz'),cpu_seconds=cpu,assigned=x['n'])
def stage(role,g=0):
    p=path('dev',g) if role=='dev' else Z/role
    y=obj(p/'audit.json.gz');assert y['source']==pin(p/'arena.json')
    z=load(y['source']);cfg=load(z['design'])
    refs=assigned(role,g)
    assert refs==cfg['models'] and identities(refs)==y['hashes']
    assert cfg['donors']==pin(Z/role/'trips.json.gz')
    slate=independent(role,refs,cfg['target']);assert slate==load(cfg['slate'])
    calls=defaultdict(Counter);unresolved=[]
    for t,row,ref in zip(slate,y['rows'],z['raw'],strict=True):
        assert [t['seed'],t['room']]==row['key'] and row['raw']==ref
        assert {v['name'] for v in row['answers']}|set(row['issues'])==set(refs)
        if row['issues']:unresolved.append([t['seed'],t['room'],row['issues']])
        for r in row['answers']:
            calls[r['name']].update(full=1,det=r['det'],inner=r['inner'],C=r['C'])
    assert all(calls[k]['inner'] and calls[k]['det'] for k in refs)
    if role in ('pilot','confirm'):
        rev=read(p/'reverse.json')
        assert len(rev['raw'])==8 and rev['count']==8*len(refs) and rev['base']==y['source']
        original={arena.unique(t):v for t,v in zip(slate,z['raw'])}
        seen=set()
        for h in rev['raw']:
            a=load(h);key0=arena.unique(a['item']);b=load(original[key0]);seen.add(key0)
            assert a['order']==b['order'][::-1] and not a['issues'] and set(a['answers'])==set(refs)
            for n,r in a['answers'].items():arena.equivalent(r,b['answers'][n])
        assert len(seen)==8 and sum(k.endswith('Elite') for k in seen)==4
    return dict(entries=len(slate),requested=cfg['target']*2,calls=calls,attempts=z['n'],missing=unresolved,
                source=pin(p/'audit.json.gz'),hashes=y['hashes'])
def main():
    safe(True);physical();rp_table12.RES=L
    cfg=read(Z/'lock.json');t=cfg['tier']
    assert cfg==read(L/'lock.json') and t==si1_budget.counts(next(q for q in si1_budget.PLANS if q[0]==t['plan']))
    assert next(q['plan'] for q in cfg['options'] if q['fit'])==t['plan']
    for k,v in cfg['code'].items():assert sha(D1/k)==v
    assert read(Z/'freeze.json')['refs']==assigned('confirm')
    assert read(Z/'domain.json')['training']==t['g']*t['n']
    tr=[stage('dev',i) for i in range(1,t['g']+1)]
    end=stage('confirm');pilot=stage('pilot')
    assert sum(m['attempts'] for m in tr)==t['dev_fights']
    assert end['attempts']==end['entries']*(1+5*t['seeds'])
    assert end['requested']==2*t['final_per_room']
    moves={r:rollout(r) for r in ['pilot','dev','confirm','demo','whole']}
    for role,metric in [('dev','dev_donors'),('confirm','confirm_donors'),('whole','whole_starts')]:
        assert moves[role]['assigned']==t[metric]
    population=table('production.csv');samp=table('samples.csv');blocks=table('blocks.csv')
    assert len(blocks)==t['physical_256_blocks']
    assert max(float(v['cpu_max']) for v in blocks)<.001
    assert sum(int(r['entries']) for r in population)==t['physical_train_fights']
    total=sum(int(r['full']) for r in population);exc=read(L/'exceptions.json')
    assert total+len(exc)==t['physical_train_fights']
    assert len([r for r in samp if r['room']==r['source']=='all'])==2*t['seeds']*t['g']
    ledger=[]
    correction=[]
    if t['g']>=8:
        for pkt in sorted(path('main',8).glob('raw/*/19476.gz')):
            a=obj(pkt)['a'];world=a['world'];proof=a['proof']
            assert world['status']=='Death' and not proof['win'] and not proof['hp']
            assert a['resource_proof']['death'] and a['resource_proof']['steps']==len(world['tape'])==21
            last=world['search_log'][-1];choice=last['options'][last['chosen']]
            assert last['step']==15 and choice['end']==dict(terminal=True,hp=0)
            assert choice['actions']==world['tape'][15:]+[0]
            assert proof['actions'][-1]=='EndTurn'
            correction.append(dict(raw=pin(pkt),producer=a['version'],entry=19476,executed=world['tape'][15:],planned=choice['actions']))
        assert len(correction)==3
    for g in range(1,t['g']+1):
        safe(True);p=path('main',g)
        learn=done('main',g);v=read(p/'gradient.json');cfg0=load(learn['plan']);proof=load(cfg0['proof'])
        assert load(v['source'])==learn and cfg0['generation']==g
        assert proof['source']==pin(p/'played.json') and load(read(p/'played.json')['design'])['refs']==sources('main',g)
        assert len(v['metrics'])==len(learn['blocks'])
        for k,b in proof['proof'].items():
            a=load(b);assert len(a)==t['n']
            for j,r in enumerate(a):
                assert (r['C']>0 and r['status']=='FULL') or r['C']==0
                assert r['gen']==g and r['producer']==k
            assert sum(r['C'] for r in a)==proof['totals'][k]['C']
        for n,e in v['chains'].items():
            assert e['stamp']==learn['final'][n]['stamp'] and e['stamp']['step']==g*t['steps_per_gen']
        ledger.append(dict(learn=pin(p/'learn.json'),audit=pin(p/'gradient.json'),proof=pin(p/'certified.json')))
    assert read(path('main',2)/'gradient.json')['resumed']
    recompute_si.main()
    seen=[]
    for old in [CD,CEX,V,U,X]:
        seen.extend(str(x) for x in (old/'work').glob('*') if x.stat().st_mtime>=BEGIN.timestamp())
    assert not seen
    emit('review.json',dict(verified=True,lock=pin(Z/'lock.json'),training=ledger,total_full=total,unresolved=len(exc),
        dev=tr,confirm=end,pilot=pilot,moves=moves,old_scratch=seen,freeze=pin(Z/'freeze.json'),
        negative=read(Z/'tested.json'),entries=pin(Z/'domain.json'),independent='anonymous rows, all contrasts, both seeds, 20k',
        termination_recheck=correction,adapter=sha(D1/'rp_boundary_si.py'),
        hashes={x.name:sha(x) for x in L.iterdir() if x.is_file() and x.name!='review.json'}))
    print(total,len(exc),end['attempts'],len(end['missing']),flush=True)
if __name__=='__main__':main()
