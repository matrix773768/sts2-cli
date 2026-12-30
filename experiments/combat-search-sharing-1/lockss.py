"""Prospective lock. Run once before generating the first held decision."""
from onliness import *
TAG='release1'
ACTIVE='b7,drawplus,noforce,same,sibling,plus,cap9,brake,own9,rank0,rank1,match,expanded'
TIMED=ACTIVE+',fast'
LAYOUTS=[
    ('hf',58000,'21312'), ('hn',58000,'20312'), ('hplus',59160,'21312'),
    ('hg',84100,'21312'), ('hs',58000,'31312'), ('hv',58000,'22312'),
    ('hd',58000,'21304')]
PRIMARY='hf@2@2,hf@12@2,hf@13@2,hf@17@2,hplus@2@2,hn@2@2,hf@2@1,hf@12@1'
def locked():
    check()
    v=get('freeze.json')
    assert v['tag']==TAG and v['head']==HEAD and v['sample']==digest(OUT/'sample.json')
    assert v['configs']==registry()and v['combat']==ACTIVE.split(',')and v['compare']==PRIMARY
    for k,h in v['code'].items():assert digest(HOME/k)==h,k
    for k,h in v['pins'].items():assert digest(OUT/k)==h,k
    return v
def freeze():
    check()
    assert not (OUT/'freeze.json').exists()
    samples=get('sample.json')
    assert digest(OUT/'sample.json')=='cb45eec53c54edd8ee89c3a1d73e91519b691328b25e84e5cc31771053af96cc'
    assert all(not (OUT/'base'/(r+'.gz')).exists()for r in samples['roles']['held'])
    assert not (OUT/'native/held').exists()
    assert len(list((OUT/'native/dev1').glob('*.gz')))==len(panel('tune'))
    assert not git('diff','--cached','--name-only')
    binaries=[TAG,'trace1','judge1','grid2','mc1','local1','route1']
    paths=['start.json','sample.json','fit/weights.json','score/e12-sparse.gz','score/localE-witness.gz',
           'score/ecompare-paired.gz','score/cases-paired.gz','clock/tune1.gz','clock/tune2.gz',
           'score/tuneContest.gz','score/tuneGate.gz','score/locTime-order.gz']
    for tag in binaries:
        f=f'bin/{tag}/'
        assert digest(OUT/f/'tree9.exe')==get(f+'pin.json')['exe']
        paths+=[f+'tree9.exe',f+'pin.json']
    h=save('freeze.json',dict(at=now(),head=HEAD,tag=TAG,phase='held',code=code(),pins={k:digest(OUT/k)for k in paths},
         agreement=digest(DOC/'LOCK.md'),sample=digest(OUT/'sample.json'),configs=registry(),
         combat=ACTIVE.split(','),serial=TIMED.split(','),clock=[72,2],layouts=LAYOUTS,
         criteria='Retain failures. Primary native H same->sibling, same->plus independent wall comparator, noforce->same scheduling. Wins/HP, common survivor paid. Paired donor clusters. Other arms secondary. Frozen NoSL.',
         compare=PRIMARY,domain=31,book=[768,2],plan='All changed roots including risk before/after. Complete blocks, time only. No outcome-dependent selection. No deployment.'))
    info('locked',h,len(locked()['combat']))
if __name__=='__main__':freeze()
