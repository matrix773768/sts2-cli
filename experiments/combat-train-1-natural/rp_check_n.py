"""Use native settlements and the independent tape boundary proof to recheck both arms."""
from prefix import *
from concurrent.futures import ProcessPoolExecutor
import gc
from paired_results import panel
def audit(args):
    s,ref,row=args
    gc.disable()
    v=obj(open_pin(ref));assert v['seed']==s==int(row['seed'])
    outcomes=[]
    for col,n in [('P','P0'),('T',NAME)]:
        a=v['arms'][n];world=a['world'];mark=a['proof']['boundary'];c=a['proof']['counts']
        assert mark['steps']==len(world['tape']) and a['verified'] and a['verification']=='FULL'
        assert all(c.get(k+'_submitted',0)==c.get(k+'_passed',0) for k in ('b','c'))
        killed={f['boss'] for f in world['settled'] if f['win'] and f['boss'] in (1,2)}
        clear=int(2 in killed);reached=any(x['room']=='Boss' and x['entry']['act']==2 for x in world['ov_fights'])
        assert clear==int(row[col+'_clear'])==(mark['milestones']['boss2'] is not None)
        assert (1 in killed)==int(row[col+'_act1'])
        assert reached==int(row[col+'_boss'])
        assert int(row[col+'_unknown'])==int(not mark['death'] and not clear)
        assert not (clear and mark['death'])
        outcomes.append(clear)
    return outcomes
def main():
    check_small()
    final=read(SMALL/'confirmation.json')
    alloc=read(open_pin(final['prefix']))
    assert alloc['fixed']==obj(open_pin(final['plan']))['roles']['confirmation'][:LIMIT]
    with (RES/'pairs.csv').open(encoding='utf8',newline='') as f:rows=list(csv.DictReader(f))
    assert len(rows)==len(alloc['fixed'])==LIMIT
    stats=panel()
    with ProcessPoolExecutor(5) as pool:
        both=np.asarray(list(pool.map(audit,zip(alloc['fixed'],final['raw'],rows,strict=True))))
    d=both[:,1]-both[:,0]
    rng=np.random.Generator(np.random.PCG64(26121807))
    draws=rng.choice(len(rows),size=(20000,len(rows)),replace=True)
    bounds=np.percentile(d[draws].mean(1),[2.5,97.5])
    p=stats['primary']
    assert np.allclose([*bounds,d.mean()],[p['low'],p['high'],p['delta']],atol=1e-12,rtol=0)
    assert [p['saved'],p['lost']]==[(d>0).sum(),(d<0).sum()]
    assert both.sum(0).tolist()==[p['old'],p['new']]
    emit('rates.json',stats)
    print(p,stats['missing'],flush=True)
if __name__=='__main__':main()
