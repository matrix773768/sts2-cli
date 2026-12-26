from map3s import *
def pick():
    rows=root();ledger=read(Z3s/'ledger.gz');total={};taken=set()
    for r,d in zip(rows,ledger,strict=True):
        assert d['rank']==r['rank']
        if d['stage']!='denied':
            r.update(stage=d['stage'],unlock=d['used'])
            total[r['rank']]=r
    chosen=[]
    def add(r):
        assert r['donor']not in taken
        assert not r['used']or r['rank']=='31529'
        taken.add(r['donor']);chosen.append(r)
    for k in PILOT+['31529']:add(total[k])
    for part,target in [('build',34),('probe',48)]:
        def eligible(r):return r['donor']not in taken and not r['used']and r['part']==part and r['stage']!='base'
        def choose(pool):
            counts=Counter(t for r in chosen if r['part']==part for t in r['unlock'])
            enc=Counter(r['enc']for r in chosen)
            return min(pool,key=lambda r:(min(counts[t]for t in r['unlock']),enc[r['enc']],int(r['rank'])))
        if part=='build':
            for r in total.values():
                if eligible(r)and len(r['unlock'])>1:add(r)
        while len(chosen)<target:
            pool=[r for r in total.values() if eligible(r)]
            normal=[r for r in pool if r['room']=='Normal']
            add(choose(normal or pool))
    assert len(chosen)==len(taken)==48
    assert chosen[6]['part']=='build'and chosen[6]['stage']=='base'
    return chosen
def lock():
    assert git('rev-parse','HEAD')==BASE3s and git('branch','--show-current')=='research/m1-rep-9d2a'
    assert not git('diff','--name-only')and not git('diff','--cached','--name-only')
    rows=pick();put3s('set.gz',rows)
    for v in [rows[:34],rows[34:]]:
        print(Counter((r['room'],r['stage'])for r in v),Counter(k for r in v for k in r['unlock']))
    assert fixed()==read(Z3s/'plan.json')['extractor']
    proof=['start.json','plan.json','first.json','ledger.gz','set.gz','tests/prod1.gz','tests/learn1.gz','tests/cross.gz','ir/prod.json','build/prod/meta.json','build/prod/code.rs','build/prod/roll.exe']
    v=dict(at=now(),base=BASE3s,tier='L+',branch=git('branch','--show-current'),config=[4,3],n=48,probe=14,
        cards=len(read(Z3s/'ir/prod.json')),code=src3s(),inputs={t:hashfile(Z3s/t)for t in proof},
        identities=sha(raw(rows)),pair='all U D search, FULL physical, checked D cold replay, no substitutions',
        excluded='previous 56 donors except 31529 regression, no new independent acceptance')
    put3s('lock.json',v);put3s(D3s/'LOCK.json',v)
def locked():
    baseline()
    v=read(Z3s/'lock.json')
    assert v==read(D3s/'LOCK.json')
    assert all(src3s()[k]==h for k,h in v['code'].items())
    assert all(hashfile(Z3s/k)==h for k,h in v['inputs'].items())
    rows=read(Z3s/'set.gz')
    assert rows==pick()and sha(raw(rows))==v['identities']
    return rows
def run():
    rows=locked();data=actual(rows);lab=Host()
    try:
        for j,r in enumerate(rows):
            path=f"run/{r['rank']}.gz"
            if (Z3s/path).exists():continue
            x=data[r['entry']];pair={}
            for mode in (j%2,1-j%2):
                u=U3('prod')
                try:
                    assert combo(x['f'],u.ir)==([],True,r['unlock'])
                    z=record(lab,u,r,x,mode);pair['UD'[mode]]=z
                    if 'error'in z or mode:show(z)
                    if 'error'in z:break
                finally:u.close()
            put3s(path,pair)
            if len(pair)==2 and all('error'not in z for z in pair.values()):
                assert signature_ss(pair['U'])==signature_ss(pair['D'])
    finally:lab.close()
if __name__=='__main__':(lock if sys.argv[1]=='lock'else run)()
