"""Evaluate the already chosen N-vs-anchor contrast under eight new shifts.
Keep all changed initial quotes on the first transfer panel, regardless of outcome.
"""
import battle9 as b
from common9 import *
from scope8 import restored
from statistics import mean,median
SEEDS=[int(sha(('s9-final-check-'+str(j)).encode())[:15],16) for j in range(8)]
def contrast():
    frozen=load('test/lock.json')
    assert frozen['configs']['N']==b.CONFIG['N'] and frozen['binary']==hashfile(EXE)
    assert all(hashfile(HERE/f)==h for f,h in frozen['code'].items())
    ids=[]
    for j,meta in enumerate(frozen['sample'][1:],1):
        q=load(f'test/{j}.gz')['results']['N']['quotes'][0]
        if q['winner']!=q['anchor']:ids.append(j)
    assert len(SEEDS)==len(set(SEEDS))==8
    assert not set(SEEDS) & {0xba3215,0xa305fa,0x891d114,0x85ae31,0xaa964b,0x75b413,107}
    rule=b.CONFIG['N'][:]
    plain=rule[:];plain[5]=1
    store('shifts/lock.json',dict(indices=ids,offsets=SEEDS,conditional=rule,plain=plain,
           archive=hashfile(OUT/'test/lock.json'),code=hashfile(HERE/'reprice9.py')))
    pool={r['rank']:r for r in b.authorized()}
    rows=[pool[frozen['sample'][j]['rank']] for j in ids]
    data=b.actual(rows)
    b.bind8()
    comparisons=[]
    estimates=[]
    with b.worker8('end8')as u,b.engine()as h:
        b.admits(rows,data,u)
        for j,r in zip(ids,rows,strict=True):
            path=OUT/f'test/{j}.gz'
            old=load(path)
            assert old['key']==key(r)
            review=load(f'cold/test/{j}.gz')
            assert review['sha']==hashfile(path) and review['results']['N']['ok']
            z=old['results']['N']
            orig=z['quotes'][0]
            f=restored(r,data[r['entry']]['f'])
            g=b.Game8(f)
            anchor=orig['anchor'];winner=orig['winner']
            def price(config,salt):
                cand=b.policy(h,g,g.init,config+[salt])
                assert cand['key']==orig['key'] and cand['anchor']==anchor
                assert [a[:5]for a in cand['options']]==[a[:5]for a in orig['options']]
                v={a[0]:a[5]for a in cand['options']}
                return v[anchor]-v[winner],cand['cut']+cand['unfinished']
            n=rule[10]
            assert n==plain[10]
            loc=OUT/f'shifts/{j}.json'
            if not loc.exists():
                out=[(price(rule,k),price(plain,k))for k in SEEDS]
                store(loc,out)
            prices=load(loc)
            assert len(prices)==len(SEEDS)
            for k,((d,bad),(p,stop))in enumerate(prices):
                comparisons.append(dict(rank=r['rank'],shift=k,n=n,conditional=d,plain=p,
                                        rejected_conditional=bad,rejected_plain=stop))
            cd=[item[0][0]/n for item in prices]
            rawp=[item[1][0]/n for item in prices]
            bill=old['results']['r']['loss']-z['loss']
            estimates.append(dict(rank=r['rank'],room=r['room'],saved=bill,initial=(orig['before']-orig['after'])/n,
                 new=mean(cd),plain=mean(rawp),positive=sum(y>0 for y in cd),gate=sum(y>=rule[11]/100 for y in cd),
                 low=min(cd),high=max(cd),same_as_r=int(orig['base_len']==len(old['results']['r']['quotes'][0]['path']) and
                   list(orig['base'].to_bytes(orig['base_len'],'little'))==old['results']['r']['quotes'][0]['path'])))
            print(j,r['rank'],round(mean(cd),4),round(mean(rawp),4),bill)
    table('REPRICE.csv',estimates)
    table('REPRICE-SHIFTS.csv',comparisons)
    store(DOC/'REPRICE-LOCK.json',(OUT/'shifts/lock.json').read_bytes())
    print('totals',len(estimates),sum(t['rejected_conditional']+t['rejected_plain']for t in comparisons))
if __name__=='__main__':contrast()
