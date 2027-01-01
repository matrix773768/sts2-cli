"""Lock the union of independent pre-label choices."""
from vectors10 import load
from net_f10 import *
from menus_f10 import request,jobs
ARMS=['N2','N1','N0','Half','NQ','Plan','Fast','Joint']
SEEDS=range(3)
def readers(n=1024):
    return {(r['arm'],r['seed']):Model(r['key'],r) for r in get(H/f'models{n}.json')}
def freeze():
    verify('DESIGN');verify('FIT')
    assert not (W/'labels/fixed').exists()
    roots,mat=load('fixed');pool=readers()
    pool.update({('Half',s):m for (a,s),m in readers(512).items()if a=='N2'})
    assert len(pool)==15
    submissions=[];ids=[];data=[];plans=[];values={};mxe=0
    for r,x in zip(roots,mat):
        k=r['root'];bundle=set();values[k]={}
        for i,w in enumerate(r['words']):
            ids.append(dict(root=k,donor=r['donor'],cell=r['cell'],candidate=i,commitment=' '.join(map(str,w)),support=r['support']))
        for s in SEEDS:
            for a in ARMS:
                if (a,s)in pool:
                    m=pool[a,s];v=m(x);i=choose(r['words'],v)
                    p=np.roll(np.arange(len(v))[::-1],1)
                    vp=m(x[p]);assert p[choose([r['words'][j]for j in p],vp)]==i
                    ext=m(np.concatenate([x,x[:1]]))[:-1]
                    mxe=max(mxe,float(abs(v-ext).max()),float(abs(v[p]-vp).max()))
                    assert mxe<1e-4 and choose(r['words'],ext)==i
                    values[k][f'{a}{s}']=v.tolist()
                else:i=r['methods'][a]
                submissions.append(dict(root=k,seed=s,arm=a,candidate=i))
                bundle.add(i)
                if s==0 and a=='N2' and i!=r['methods']['Plan']:plans.append(request(r,[i,r['methods']['Plan']],4))
        data.append(request(r,sorted(bundle),16))
    plans.sort(key=lambda r:sig(['plan',r['root']]))
    table('menu',ids);table('picks',submissions);log(W/'choices.gz',values)
    fixed=[D/'menu.csv',D/'picks.csv',W/'choices.gz',W/'fixed.gz',W/'tensor/fixed.npy',D/'FIT.json',D/'DESIGN.json',
        E/'freeze_f10.py',H/'models1024.json',H/'models512.json']+list((H/'models').glob('*.npz'))
    pin('PREDICT',dict(arms=ARMS,seeds=list(SEEDS),real=0,requests=sig(data),plan=sig(plans[:12]),added_max=mxe,
        policy='N2/seed0 vs Plan first 12 disagreements; independent stream, four paired Plan replays per candidate'),fixed)
    jobs('fixed',data)
    jobs('plan',plans[:12])
if __name__=='__main__':freeze()
