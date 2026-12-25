"""Version, population, raw receipt and curve checks. Safe after sealing."""
from verify4 import *
from online4 import schedule,name
from auditonline4 import verified
def identity():
    x=read(K/'open.json');m=read(K/'lock.json');assert x['commit']==m['parent']
    assert hashfile(K/'lock.json')==hashfile(D/'LOCK.json')
    assert hashfile(K/'survey-lock.json')==hashfile(D/'SURVEY-LOCK.json')
    for k,v in x['weights'].items():assert hashfile(A/k)==v
    assert source(K2/'build/h2/source')==x['engine']
    for k,v in x['rules'].items():assert source(CORE/k/'src')==v
    c=m['confirmation_lock']
    for k,v in c['code_and_weights']['code'].items():assert hashfile(X/k)==v
    assert hashfile(native())==c['code_and_weights']['native']
    assert source(K/'build/v1/source')==read(K/'build/v1/meta.json')['source']
    assert sha(raw(source(K/'screen')))==c['survey_hash']
    assert source(K/'pilot')==c['pilot_costs']
    assert c['sample_lists']['sha']==hashfile(K/'design.json')
    gen={'r':source3,'k':source3,'s':packed0,'u':auditor,'w':writer,'c':cached,'b':source4,'l':clocked,'d':narrow0}
    bins=[]
    for f in sorted((K/'build').glob('*/dp.exe')):
        cfg=read(f.parent/'meta.json');tag=f.parent.name
        src=f.parent.with_suffix('.rs')
        assert cfg['binary']==hashfile(f)and cfg['src']==hashfile(src)
        assert gen[tag[0]](tag).encode()==src.read_bytes(),tag
        bins.append(tag)
    assert bins
    return bins
def narrow0(tag):
    from lower4 import narrow
    return narrow(tag)
def packed0(tag):
    from slab4 import packed
    return packed(tag)
def audit_controls():
    ctr=Counter();ck=read(K/'pilot/checks.gz')
    assert len(ck['modes'])==70
    for i,a,r,(x,y)in ck['modes']:
        assert r['v']=={k:l for k,(l,u,w)in x['v'].items()}
        assert {k:v[:2]for k,v in x['v'].items()}=={k:v[:2]for k,v in y['v'].items()}
        ctr['controls']+=len(x['v'])
    assert read(K/'pilot/7-10-4-1.json')['v']==read(K/'pilot/7-10-4-3.json')['v']
    for i,a in [(7,0),(19,1),(7,4)]:
        ys=loadpath(i,a,'cache-test')
        assert len(ys)==len(loadpath(i,a))
        for y,p in zip(ys,loadpath(i,a)):
            assert y['v']==p['v'];ctr['cache_matched']+=len(p['v'])
    for a in g1:
        old={z['root']:z['lower']for z in csv.DictReader((PAR/'ROOTS.csv').open())if z['i']=='7'and z['a']==str(a)}
        assert len(old)==20 and all(v[:2]==[old[k]]*2 for k,v in composed(7,a)[-1]['v'].items())
        ctr['parent']+=len(old)
    return ctr
def audit_online():
    assert len(list(schedule()))==184==len(list((K/'online').glob('*.gz')))
    rows=Counter();lab=Lab()
    for s,i,a,l in schedule():
        f=name(s,i,a,l);x=read(f);v=lab(seed=seed(s,i,a),init=True,actions=x['tape'])
        assert x['digest']==sha(raw(v))
        counts0=Counter();g,c,H=replay(x['n'],v,counts0)
        assert c==x['loss']and counts0['win']==x['win']
        rows['runs']+=1;rows['fallback']+=int(x.get('fallback',0))
        if l!='state':continue
        audit=read(verified(s,i,a))['stops'];rest=read(K/f'live-rest/{cell(i,a)}-{s}.gz')
        assert not set(audit).intersection(rest)
        z=audit|rest
        for q in x['curve']:
            r=z[str(q['t'])];assert r['v']==[q['L'],q['U']]and r['actions']==q['moves']
            rows['snapshots']+=1;rows['options']+=len(q['moves'])
        rows['actual_distinct']+=len(audit)
    lab.close();return rows
def audit_design():
    data=read(K/'design.json');all0=[s for lst in data.values()for s,i,k,h in lst]
    assert len(set(all0))==len(all0)and min(all0)>=100000
    samples=Counter();moves=Counter()
    for s,i,k,h in data['paired']:
        for a in g2:
            pairs=read(dst(s,i,a));c=read(dst(s,i,a,'cold'))
            for arm in 'PW':
                r=pairs[arm]
                assert c[arm][:3]==[r['digest'],r['history'],r['loss']]
                assert r['n']==seed(s,i,a)and r['k']==k
                assert r['w']['por']['cap']==(192 if arm=='P'else 2816)
                moves.update(r['c']);samples[arm]+=1
            samples['same_trace']+=pairs['P']['digest']==pairs['W']['digest']
    assert samples['P']==samples['W']==980
    return dict(samples=samples,events=moves)
def info():
    return dict(build=identity(),controls=audit_controls(),online=audit_online(),native=audit_design())
if __name__=='__main__':print(info(),now())
