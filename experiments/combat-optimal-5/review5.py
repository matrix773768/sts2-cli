"""Read-only reconstitution from the original ledgers and frozen plans.
Use 'main' to verify after sealing. 'final' records one closing receipt."""
from opt import *
import numpy as np,freeze5,gate5,stats5
from fractions import Fraction as F
def same(name,rows):
    stream=io.StringIO()
    wr=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
    wr.writeheader();wr.writerows(rows)
    assert (DOC/(name+'.csv')).read_bytes()==stream.getvalue().encode(),name
def main():
    x=read(J/'open.json')
    assert x['commit']=='4ba8e8001e2e4b6247610205288333d29e3e3114'
    assert x['branch']=='research/m1-rep-9d2a'
    assert hashfile(PACK/'check5.py')==hashfile(HOME/'check5.py')
    freeze5.check()
    cfg=gate5.locked()
    tests=spec.selftest()
    parent=spec.parent(R)
    c=stats5.ready()
    assert c['tier']=='L+'
    print('ready',len(tests),parent,c['tier'],now(),flush=True)
    rows,times=stats5.flatten()
    assert len(rows)==13440
    head=(PACK/'results.csv').read_text('utf-8-sig').strip().split(',')
    same('RESULTS',[{k:r[k]for k in head}for r in rows]);same('MEASURES',times)
    mean,bounds,ci,loo=stats5.boot(rows)
    arms,groups=stats5.aggregate(rows,times)
    for n,z in [('LATENCY',arms),('SCORES',groups),('CI',ci),('CLUSTERS',loo)]:same(n,z)
    supplied=spec.paired(spec.read(DOC/'PLAN.csv'),spec.read(DOC/'RESULTS.csv'),spec.TIERS[c['tier']])
    supplied['by_i']={str(k):v for k,v in supplied['by_i'].items()}
    assert supplied==read(DOC/'PAIRED.json')==read(J/'primary.json')['summary']
    assert np.allclose(supplied['savings'],mean,rtol=0,atol=1.e-12)and np.allclose(supplied['ci95'],bounds.T,rtol=0,atol=1.e-12)
    assert all(F(sum(r[k+'_loss']-r['x_loss']for r in rows),len(rows))>=2 for k in 'pw')
    assert supplied['hp_threshold_only']and supplied['cpu_x_over_p']<=5 and supplied['fallback_count']==0
    assert supplied['deaths_PWX']==[91,88,14]
    tab={}
    for name in ['COVERAGE','COVERAGE-AFTER']:
        z=spec.coverage(list(spec.read(DOC/(name+'.csv'))))
        assert z['indexed']==8192 and z['status']==dict(known=109,excluded=8083)
        tab[name]=z['missing']
    v=read(J/'coverage/cold-portfolio.gz')
    assert v['code']==hashfile(HOME/'expread5.py')
    index={int(x['rank']):x for x in spec.read(DOC/'REAL.csv')}
    matched=Counter();total=steps=0
    assert len(index)==len(v['rows'])==len({r['k']for r in v['rows']})==109
    for r in v['rows']:
        row=index[int(r['k'])]
        assert row['domain']==r['domain']
        if not r['rows']:
            assert not row['terminal_loss'];continue
        matched[r['domain']]+=1
        assert len(r['rows'])==(13 if r['domain']=='dev'else 11)
        assert r['rows'][0][:3]==['chosen',int(row['terminal_loss']),int(row['dead'])]
        total+=len(r['rows']);steps+=sum(q[3]for q in r['rows'])
    assert (total,steps)==(850,13170)and matched=={'dev':62,'transfer':4}
    print('main',len(rows),mean,bounds.T,supplied['cpu_x_over_p'],matched,total,steps,now(),flush=True)
    return dict(parent=parent,kit=tests,primary=supplied,coverage=tab,paths=total,steps=steps,adapter=cfg['adapter'])
def final():
    result=main()
    assert git('rev-parse','HEAD')==read(J/'open.json')['commit']and git('branch','--show-current')=='research/m1-rep-9d2a'
    assert hashfile(Path('C:/Users/31830/Downloads/COMBAT-OPTIMAL-5-NIGHT.zip'))==read(J/'open.json')['kit_zip']
    for name,n in [('PANEL',906),('STENCIL',84),('SUPPLEMENT',55)]:
        rows=list(spec.read(DOC/(name+'.csv')))
        assert len(rows)==n
        result[name]=hashfile(DOC/(name+'.csv'))
    import supplement5
    fixed,prices=supplement5.summary()
    same('SUPPLEMENT',list(fixed.values()));same('REPRICE',prices)
    assert Counter(z['result']for z in fixed.values())==dict(equal=29,interval=15,lower=11)
    for tag,fail in [('fy1',54),('coin1',13)]:
        assert len(read(J/f'generated/sequence/{tag}/repeat.gz')['records'])==fail
    for tag,n in [('fy2',7800),('coin2',7000)]:
        q=read(J/f'generated/sequence/{tag}/test.json')
        assert q['count']==n and not q['issues']
    result.update(at=now(),seconds=time.monotonic()-MONO,free=safe(),src=hashfile(HOME/'review5.py'))
    print('final',store('review-final.json',result),now(),left())
if __name__=='__main__':(final if sys.argv[1]=='final'else main)()
