"""Addendum for auxiliary queue learning allowed by PLAN `C / SEARCH.
No formal training, no sharing fitted donors with combat panel or late roots."""
from nbase import *
import csv
Z=T/'student'
def freeze():
    checktime(7600)
    path=T/'pool/b2'
    z=read(path/'done.json');status=read(path/'verified.json');assert status['sha']==fh(path/'done.json')
    f=path/'bound-v12/bound-32768.csv';assert fh(f)==z['files'][f.name]
    with f.open(encoding='utf-8-sig',newline='') as h:panel={r['world_key']for r in csv.DictReader(h)}
    assert len(panel)==status['unique']
    roles=read(T/'roles.gz');assert fh(T/'roles.gz')==read(T/'protocol.json')['sha_roles']
    fixed={t[3]for t in roles['fixed_development']};ex={t[3]for k,v in roles.items() if k!='fixed_development'for t in v}
    available=sorted(fixed-panel,key=lambda m:sig(['sibling-public/train',m]))
    assert not ex.intersection(available) and len(available)==19677
    u=set(available[:7168]);by=defaultdict(list)
    assert fh(path/'eligible.csv')==z['eligible']
    with (path/'eligible.csv').open(encoding='utf-8-sig',newline='') as h:
        for r in csv.DictReader(h):
            if r['world_key']in u:
                assert r['origin']=='od1-fresh' and not r['deep_i']
                by[r['world_key']].append(r)
    groups=Counter();ids=set();pairs=Counter();rows=[]
    for i,m in enumerate(available[:7168]):
        # Every seventh donor is for monitoring. Use two different fights per donor if available.
        q=sorted(by[m],key=lambda r:sig(['sibling-public/index',r['entry_key']]))[:2]
        arm='monitor'if i%7==0 else 'fit'
        for k,r in enumerate(q):
            assert r['entry_key'] not in ids
            ids.add(r['entry_key']);pairs[arm]+=1
            # One unfiltered start plus one hash-picked position. First item has no difficulty filter.
            rows.append(dict(master=m,step='pick' if k else 0,force=None,j=int(r['j']),cell=r['act']+'.'+r['room'],
                     enc=r['enc'],binding=r['entry_key'],fold=arm,rank=i))
        groups[arm]+=1
    assert all(m in by for m in u)
    for experiment in ['a1','ah1','joint1']:assert not u.intersection(r['master']for r in read(T/'roots'/experiment/'roster.gz'))
    payload=dict(at=now(),initial=fh(T/'protocol.json'),panel=status['sha'],inputs=fh(path/'eligible.csv'),chosen=put(Z/'fit.gz',rows),
        fixed_donors=len(panel),available=len(available),groups=groups,decisions=pairs,code=fh(Path(__file__)),
        reason='PLAN C and SEARCH permit isolated proposal fitting after diagnostics. Pure sketch 28/457, agenda + sketch 90/457, 441/457 already share a first move. No formal policy, value, Actor or production changes.',
        roll='Used identities are a separately reserved, previously unused part of the development source. No fit on blind, late, published combat panel, or prior diagnostic roots. Every sibling withheld together.',
        inputs_public='Only visible hand and enemy resources, legal actions, local rank and tree geometry. No future random values, trajectory labels, W choices, seeds, keys, ids, model outputs or archived actions available at deployment.',
        labels='Frozen Width processed through parity-checked lookup. Classify deferred edges along high value C and terminal lines and committed paths. Observed training prefixes only. Internal validation by donor. Final comparison keeps its original lock.',
        slices='First 224 donors for throughput. Prefix multiples of 224 up to 7168 selected by clock and resources only. May resume interrupted donors without replacement.')
    assert put(Z/'fit-lock.json',payload)==put(D/'FIT-ADDENDUM.json',payload)
    print(groups,pairs,now())
if __name__=='__main__':freeze()
