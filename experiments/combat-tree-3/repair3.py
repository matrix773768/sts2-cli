"""Erratum on the diagnostic H dispatcher. Replay the entire planned group.
The locked source, scheduled rows and all original failures remain untouched."""
from surface3 import *
import importlib.util
spec=importlib.util.spec_from_file_location('t3_release',HOME/'run3.py')
release=importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)
check,stored,number8=release.check,release.stored,release.number8
def high():
    check()
    group='review';rows=get('roster.gz')['data'][group]
    assert len(rows)==32
    with batch()as svc:
        for j,r in enumerate(rows):
            prev=get(number8(group,j,0))['results']['H']
            # H was mis-labelled T in the dispatch map. B1's price rule
            # is unchanged. Give the planned higher cap explicitly.
            q=fight(svc,r,0,'B',1400)
            if 'error'not in q:
                assert q['decisions'][0]['path']==get(stored(group,j))['paths']['H']
            if 'error'not in prev:assert prev['tape']==q['tape']
            print(j,prev.get('error','').splitlines()[-1:]or 'orig',preview(dict(H=q)))
            save(f'high/{j}.gz',dict(entry=r['entry'],cap=1400,prior=digest(OUT/number8(group,j,0)),H=q))
def merged(group,i,j):
    x=get(number8(group,i,j))
    if not j:
        if group=='review' and (OUT/f'high/{i}.gz').exists():
            q=get(f'high/{i}.gz')
            assert x['entry']==q['entry'] and q['prior']==digest(OUT/number8(group,i,j))
            x['results']['H']=q['H']
        if 'error'in x['results']['P']and (OUT/f'correct/{group}-{i}.gz').exists():
            z=get(f'correct/{group}-{i}.gz')
            assert z['original']==x['results']['P'] and z['extra']['proof']=='G3'
            x['results']['P']=z['result']
    return x
if __name__=='__main__':high()
