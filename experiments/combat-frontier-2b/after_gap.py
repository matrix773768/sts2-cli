"""Expose receipts beyond the first broken synchronous column without using them for performance claims."""
from later_gap import *
def extra_traces():
    start()
    os.environ['POR_FAULTS']=str(OUT/'faults')
    cases=data('recheck/later.gz')['cases']
    for p in sorted((OUT/'fail/later').glob('*.gz')):
        failed=data('fail/later/'+p.name);g=cases[failed['j']];r=g['r']
        for i in data('partial/later/'+p.name)['missing']:
            if i==failed['idx']:continue
            key=f'faults/later-more-{p.stem}-{i}.gz'
            if (OUT/key).exists():continue
            z=data(f'partial/single/{p.stem}-{i}.gz')
            old=set((OUT/'hosts').glob('*/faults/c-*.json'))
            with closing(port.Host('reval'))as h,closing(port.Paired())as probe:
                h.paired=probe
                try:port.run(h,port.base(r,h.probe),r,z['opt'],False)
                except RuntimeError:pass
                else:raise AssertionError('not reproduced')
                found=list(set((OUT/'hosts').glob('*/faults/c-*.json'))-old)
                assert len(found)==1
                d=read(found[0]);a,b=d['wanted'],d['reached']
                names=[k for k in a if a[k]!=b[k]]
                v=port.frames(r,failed['ticket'],d['tape'],probe,g['at'])
                assert v[-1]['board']==d['actual']and v[-2]['board']==d['before']
                put(key,dict(source=digest(p),trace=found[0].relative_to(OUT).as_posix(),step=d['step'],diff=names,physical=True))
                print(key,names,d['step'],[[r['kind']for r in u['discard'][-4:]]for u in (a,b)])
def raw_files(n):
    assert n==account()
    guard()
    manifests=[];errors=[]
    cases=data('recheck/later.gz')['cases']
    for j,g in enumerate(cases):
        guard()
        with gzip.open(EXP/f'aligned{n}-{j:02}.csv.gz','rt',encoding='utf8',newline='')as f:
            original=list(csv.DictReader(f))
        out=[]
        for k in range(n,96):
            sub=f"later/{g['name']}-{k-32}.gz"
            gap=(OUT/'fail'/sub).exists()
            partial=data(('partial/'if gap else 'recheck/')+sub)
            assert partial['ticket']==common(TAG2,g,k)
            ref=partial['runs'][0]
            for i,b in enumerate(partial['runs']):
                r=original[192*i+k]
                assert int(r['ticket'])==partial['ticket']and int(r['position'])==i
                assert r['T']==''
                if b:
                    r.update(T=b['settled'],T_delta=b['settled']-ref['settled']if ref else '',
                        T_won=int(b['won']),T_ns=b['whole'],T_paid=b['paid'],T_drink=b['drink'],T_actions=len(b['tape']))
                else:
                    fail=data('fail/'+sub)
                    name=Path(sub)
                    detail=data('faults/later-'+name.name if i==fail['idx']else f'faults/later-more-{name.stem}-{i}.gz')
                    z=read(OUT/detail['trace'])
                    errors.append(dict(j=j,position=i,index=r['index'],column=k,ticket=r['ticket'],physical=detail['physical'],
                          step=detail['step'],fields=' '.join(detail['diff']),trace=detail['trace'],
                          wanted=' '.join(d['kind']for d in z['wanted']['discard'][-3:]),
                          reached=' '.join(d['kind']for d in z['reached']['discard'][-3:])))
                r.update(status='missing'if not b else 'no_anchor'if not ref else 'complete',eligible=0)
                out.append(r)
        manifests.append(export(f'unscored-{j:02}',out))
    assert sum(r['rows']for r in manifests)==401*(96-n)
    save(DOC/'UNSCORED-MANIFEST.csv',manifests);save(DOC/'UNSCORED-MISSING.csv',errors)
    print(len(errors),sum(r['rows']for r in manifests),len(manifests))
if __name__=='__main__':
    if sys.argv[1]=='trace':extra_traces()
    elif sys.argv[1]=='export':raw_files(int(sys.argv[2]))
