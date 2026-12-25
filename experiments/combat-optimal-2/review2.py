"""Standalone read of the locked inputs, layer evidence, original pair tapes and light estimates."""
from cold2 import *
from decide import decision,rawfile
import numpy as np
def clean(s):
    return [x for x in s.splitlines()if 'combat-optimal-2/'not in x]
def check():
    assert __debug__
    o=read(K/'open.json');m=read(K/'lock.json')
    assert o['branch']=='research/m1-rep-9d2a'
    if (K/'closed.json').exists():
        assert '--record'not in sys.argv and read(K/'closed.json')['base']==o
    else:
        assert o['branch']==git('branch','--show-current')
        assert git('rev-parse','HEAD')==o['commit']and not git('diff','--cached','--name-only')
        assert clean(o['status'])==clean(git('status','--porcelain','--untracked-files=all'))
    assert hashfile(K/'lock.json')==hashfile(D/'LOCK.json')and m['run']['assets']==hashfile(K/'open.json')
    assert hashfile(K/'design.json')==m['design'] and source(KIT)==o['kit']
    assert all(hashfile(X/k)==h for k,h in m['run']['source'].items())
    assert source(K2/'build/h2/source')==o['engine']
    assert all(source(CORE/k/'src')==h for k,h in o['rules'].items())
    assert all(hashfile(A/k)==h for k,h in o['weights'].items())
    assert hashfile(native())==m['run']['binary_hashes']['v1']['sha256']
    assert source(K/'build/v1/source')==read(K/'build/v1/meta.json')['source']
    for tag in ('k1','k2','r1'):
        h=hashfile(K/f'build/{tag}/dp.exe')
        assert h==read(K/f'build/{tag}/meta.json')['binary']
        if tag!='r1':assert h==m['run']['binary_hashes'][tag]
    design=read(K/'design.json')
    assert len({s for rows in design.values()for s,*_ in rows})==sum(map(len,design.values()))==613
    assert len(read(OUT/'tests.json')['negative'])==6
    assert read(K/'native-review.json')['count']['fights']==8130
    rs=csvrows('ROOTS');oset=csvrows('OPENING')
    levels=csvrows('DEPTH');mg=csvrows('MARGINAL');dec=csvrows('DECISIONS')
    assert (len(rs),len(oset),len(levels),len(mg),len(dec))==(481,11321,695,72,160)
    y={};sm={};arms={};ctr=Counter();orig={}
    for i,a in cases():
        ix,ed=str(i),str(a)
        pr=read(file(i,a));re=read(review(i,a));ts=pr['t']
        assert re['sha']==hashfile(file(i,a))and re['witness']==len(pr['graph'])
        assert pr['lock']==mhash()and re['t']==ts
        ctr['witness']+=len(pr['graph']);ctr['reveal']+=re['reveals']
        rows=[r for r in rs if r['i']==ix and r['a']==ed]
        assert {r['root']for r in rows}=={rid(g)for g in roots(i)}
        for r in rows:
            k=r['root'];assert r['proof']==re['sha']and r['reader']==hashfile(review(i,a))
            assert re['reader']['v'][k]==r['lower']==r['upper']
            assert int(r['first'])==min(z['t']for z in pr['layers']if z['v'][k][0]==z['v'][k][1])
            hands=[v for v in oset if v['deck']==DECKS[a]and v['root']==k]
            assert sum(F(z['weight'])for z in hands)==1
            assert sum(F(z['lower'])*F(z['weight'])for z in hands)==F(r['lower'])
        for r,v in zip([x for x in levels if x['i']==ix and x['a']==ed],pr['layers'],strict=True):
            assert json.loads(r['bounds_by_root'])==v['v']and int(r['t'])==v['t']
        y[i,a]=sum(F(r['lower'])*F(r['weight'])for r in rows)
        master=sorted((k,s)for s,j,k,h in design['pairs']if i==j)
        vals=defaultdict(list)
        for k,s in master:
            u=read(rawfile(i,a,s));ctr['pairs']+=1
            assert u['k']==k and u['master']==s
            for arm in 'PW':
                v=u[arm]
                assert v['por']['cap']==(192 if arm=='P'else 2816)
                assert v['world']==seed(s,i,a)
                win,hp=v['end'][0];loss=70-hp if win else 64
                vals[arm].append(loss);ctr[arm+'death']+=int(not win)
                orig[i,a,arm,s]=loss
        logs=read(decision(i,a))
        for z in logs:
            assert z['loss']==orig[i,a,z['arm'],z['master']]
            assert z['win']or i==7
        for arm in 'PW':
            r,=[v for v in dec if v['i']==ix and v['a']==ed and v['arm']==arm]
            assert int(r['n'])==len(master) and float(r['mean'])==sum(vals[arm])/len(master)
            assert (r['gap']=='')==(i==7)
            cnt=[p for z in logs if z['arm']==arm for p in z['log']]
            assert len(cnt)==sum(int(r[k])for k in ('pool_opt','pool_miss','pool_unknown','no_options'))==int(r['segments'])
            assert sum(F(p['lo'])>0 for p in cnt)==int(r['miss'])==sum(int(r[k])for k in ('opt_available_missed','miss_with_pool_miss','miss_unaligned'))
            assert all(F(p['lo'])==F(p['hi'])>=0 for p in cnt)
            assert abs(float(sum(F(p['lo'])for p in cnt)/len(master))-float(r['q_per_fight']))<1e-11
            ctr['visited']+=len(cnt);arms[i,a,arm]=np.array(vals[arm]).reshape(len(rows),-1)
        if a:
            row,=[r for r in mg if r['i']==ix and r['a']==ed]
            v=y[i,0]-y[i,a];assert F(row['gain'])==v
            for arm in 'PW':
                x=arms[i,0,arm]-arms[i,a,arm];g,n=x.shape
                rng=np.random.default_rng(89223+i)
                js=rng.integers(n,size=5000*g*n).reshape(5000,g,n)
                sim=sum(x[j][js[:,j,:]].sum(axis=1)for j in range(g))/(g*n)
                lo,hi=np.quantile(sim,[0.025,0.975]);p=x.mean()
                for k,b in zip(['d@','d@_low','d@_high','J@','J@_low','J@_high'],[p,lo,hi,float(v)-p,float(v)-hi,float(v)-lo]):
                    assert abs(float(row[k.replace('@',arm)])-b)<1e-10
                assert int(row['reverse'+arm])==int(v>0 and hi<0 or v<0 and lo>0)
    assert y[0,0]==F(20848936931,2772521136)
    assert sum(y[i,0]>v for (i,a),v in y.items()if a)==62
    assert ctr['pairs']==4065 and ctr['visited']==36945 and ctr['witness']==717203
    print(ctr,now())
    return dict(checks=ctr,sha=mhash(),tables={f.name:hashfile(f)for f in D.glob('*.csv')},frozen=m['frozen'])
def mhash():return hashfile(K/'lock.json')
if __name__=='__main__':
    data=check()
    if (K/'review-final.json').is_file():assert read(K/'review-final.json')==data
    if '--record'in sys.argv:
        put(K/'confirmed.json',dict(cells=80,tier='L+',native=hashfile(K/'native-review.json'),lock=mhash(),tested=hashfile(OUT/'tests.json')))
        put(K/'review-final.json',data)
