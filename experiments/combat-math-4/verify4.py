"""Cold arithmetic verifier. Do not import any MATH-4 generator, evaluator or scoring function."""
from ctx4 import D4,Z4,Z3,D3,W,BASE4,git,read,hashfile,sha,raw,put4,now,rules4,dp,math3
from fractions import Fraction as F
from collections import Counter
def key(st):
    t,g,h,b,e,d=st
    return (t,tuple(g),tuple(h),tuple(b),e,d)
def chance():
    cnt=Counter()
    for p in (Z4/'chance').glob('*.gz'):
        base,*trials=read(p)
        truth={key(s):(F(v),a)for s,v,a in base['cache']}
        for trial in trials:
            assert base['path']==trial['path']and base['value']==trial['value']
            for s,v,a in trial['cache']:assert truth[key(s)]==(F(v),a)
            for s,l in trial['lower']:assert truth[key(s)][0]>=l
            for st,path,j,bound,lim,n in trial['cuts']:
                t,g,h,b,e,d=key(st);c,opts,den,length=rules4.boundary(4,g,h,b,e,d,path)
                assert length==len(path)
                value=F(c);mass=F(0);children=0
                for tick,y,r,hh,ee,dd,w in opts:
                    assert w>0
                    if tick:
                        assert t>1
                        deals,m=rules4.draws(4,0,r)
                        for hand,left,a in deals:
                            value+=F(a*w,m*den)*truth[t-1,y,hand,left,ee,dd][0]
                            mass+=F(a*w,m*den);children+=1
                    else:
                        value+=F(w,den)*truth[t,y,hh,r,ee,dd][0];mass+=F(w,den);children+=1
                assert children==n and mass==1 and value>=F(bound)>F(lim)
                cnt['cuts']+=1
            cnt['lb_checks']+=len(trial['lower'])
    return cnt
def verify():
    assert git('rev-parse','HEAD')==BASE4
    lock=read(Z4/'lock.json')
    for path,h in lock['refs'].items():assert hashfile(Z4/path)==h
    for p in ('open','lock','chain'):assert hashfile(Z4/f'{p}.json')==hashfile(D4/(p.upper()+'.json'))
    for k,h in read(Z4/'open.json')['parents'].items():assert hashfile(W/k)==h
    roots={r['name']:r for r in read(Z4/'roots.gz')};assert len(roots)==17
    actual={r['name']:{tuple(x['path'])for x in r['candidates']}for r in read(Z4/'moves.gz')}
    seen=set();values={};refs={};stats=Counter()
    for x in math3.read(D4/'QUOTES.csv'):
        n=x['id'];r=roots[n];a=x['arm'];u=read(Z4/x['ref']);p=u['pilot']
        assert (n,a)not in seen and u['id']==n and u['arm']==a and u['public']==x['public']==r['public']
        seen.add((n,a));assert tuple(p['path'])in actual[n]
        path=' '.join(dp.ACT[k]if k!=14 else 'L'for k in p['path'])
        assert path==x['segment']and x['first']==path.split()[0]
        c=u['clock'];diff=[j-i for i,j in zip(c['before'],c['after'])]
        assert c['cpu']==sum(diff[1:4])and c['wall']==diff[0]and min(diff)>=0
        assert len(u['times'])==u['n']==int(x['reps'])and c['cpu']/u['n']==float(x['cpu_ns'])
        assert int(x['search_ns'])==sorted(u['times'])[u['n']//2][0]
        if r['mask']==12:
            assert not x['regret']and not x['Qstar'];stats['unknown']+=1
        else:
            if n not in refs:
                file=Z4/f'proof/{n}.gz'if n[0]=='P'else Z3/f'proof/main-{n}.gz'
                ref=read(file);refs[n]=ref
                assert ref['root']==r['public']and F(ref['lo'])==F(ref['hi'])and F(ref['mass'])==0
                g,h,b,e,d=r['st']
                assert {dp.show(k)for k in rules4.segments(4,tuple(g),tuple(h),e)}==set(ref['options'])
                assert min(F(v[1])for v in ref['options'].values())==F(ref['lo'])
            q=refs[n];c,l,h=q['options'][path];assert l==h==x['Qstar']and x['Vstar']==q['lo']
            loss=F(l)-F(q['lo']);assert loss==F(x['regret'])and loss>=0
            values[n,a]=loss;stats['scored']+=1
    assert len(seen)==105 and len(refs)==14
    for n in roots:
        need=['D2','B2','C','C1','U']+([]if n[0]=='P'else['D3','D5','A','B'])
        assert all((n,k)in seen for k in need)
    for row in math3.read(D4/'PAIRS.csv'):
        s=int(row['s']);idx=next(i for i,v in enumerate(read(Z4/'chain.json')['plan'])if v['s']==s)
        receipt=read(Z4/f'cold/{idx}.gz')
        assert row['status']=='FULL'and int(row['saving'])==receipt['D2']['loss']-receipt['C1']['loss']
        for k,r in receipt.items():
            assert r['init']==row['init']and r['steps']==int(row[k+'_steps'])and r['loss']==int(row[k])and r['cpu']==int(row[k+'_cpu'])
            stats.update(battles=1,steps=r['steps'],plans=int(row[k+'_quotes']),fallback=int(row[k+'_fallback']))
    for row in math3.read(D4/'FORKS.csv'):
        q=read(Z4/('proof/fork-'+row['master']+'.gz'))
        for k in ('D2','C1'):
            _,l,h=q['options'][row[k]]
            assert l==h==row[k+'_Q'] and float(F(l)-F(q['lo']))==float(row[k+'_regret'])
    for row in math3.read(D4/'LOCAL.csv'):
        adjust=max(F(row['p'+str(j)])*int(row['shot'+str(j)])for j in range(2))
        assert adjust==F(row['credited'])and abs(float(adjust)-float(row['measured']))<1e-8
        stats['local_checks']+=1
    stats.update(chance());stats.update(roots=len(roots),exact=len(refs),corrections=sum(values[n,'C1']<values[n,'D2']for n in refs),
        regressions=sum(values[n,'C1']>values[n,'D2']for n in refs))
    assert stats['battles']==16 and stats['fallback']==0
    print(stats)
    put4(D4/'REVIEW.json',dict(at=now(),stats=stats,lock=hashfile(Z4/'lock.json'),pairs=hashfile(Z4/'chain.json')))
if __name__=='__main__':verify()
