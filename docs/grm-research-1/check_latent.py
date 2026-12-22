"""Separate raw-tree and planning check. No imports of adaptation or scoring."""
from lab import *
F=D/'latent'
def main():
    lock=js('latent-lock.json')
    assert all(fh(p)==v for p,v in lock['source'].items())
    assert all(fh(F/p)==v for p,v in lock['inputs'].items())
    assert fh(F/'public.gz')==lock['public']
    cases=unpack(F/'public.gz')
    assert len(set(t['seed']for t in cases))==len(cases)
    file=D/'turn/latent/truth'
    assert unpack(file/'commands.gz')==[w for c in cases for w in c['commands']]
    pairs=[];ref=[];total=0
    for source in (F/'screen',file):
        for f in sorted(source.rglob('raw*0.gz')):
            g=f.with_name(f.name.replace('-0.gz','-1.gz')if '-'in f.name else 'raw1.gz')
            assert fh(f)==fh(g)
            if source==file:assert f.stat().st_mtime_ns>=Path('latent-lock.json').stat().st_mtime_ns
            vals=unpack(f)
            assert type(vals)==list
            pairs.append(dict(name=f.relative_to(D).as_posix(),n=len(vals),nodes=sum(map(len,vals)),digest=fh(f)))
    for i in range(0,len(cases)*2,48):
        blobs=unpack(file/f'raw{i}-0.gz')
        for r,tree in enumerate(blobs):
            t=cases[(r+i)//2]
            z={}
            for v in tree:
                p=str(v[0]).lstrip('0')
                assert p not in z
                u=v[4]+(2*(t['pressure']-v[2])if v[4]>0 and v[2]<t['pressure']else 0)
                z[p]=[t['x'][1]-u,[v[3],v[4],v[5],v[2],v[6],v[7]]]
            for v in tree:
                p=str(v[0]).lstrip('0')
                assert set(p+str(i+1)for i in range(4)if v[18]&(1<<i))=={w for w in z if w[:-1]==p and w}
            total+=len(tree);ref.append(z)
    reference=unpack(F/'reference.gz')
    assert [q for s in reference for q in s]==ref
    results=unpack(F/'decisions.gz')
    accounts={};stored=0
    for arm,h in lock['methods'].items():
        saved=F/'forecasts'/(arm+'.gz')
        assert fh(saved)==h
        out=unpack(saved)
        rows=[r for r in results if r['arm']==arm]
        assert len(rows)==len(out)==len(cases)
        ctr=Counter()
        for i,(t,pair,row)in enumerate(zip(cases,out,rows)):
            actual=reference[i]
            check=pair[1]
            # independently choose best option then shortest lexicographic plan
            true_best=[max(item[0]for item in y.values())for y in actual]
            possible=any('4'in path for path in actual[1])
            maxp,armno,lenp,q=min((-v[0],w,len(j),j)for w,b in enumerate(check)for j,v in b.items())
            assert armno==row['selected']and q==row['plan'][1:]
            path=q
            while path not in actual[armno]:path=path[:-1]
            score,status=actual[armno][path]
            correct=score==max(true_best)and (q==path or status[1]==0)
            whole=int(actual==check)
            assert whole==row['entire'] and int(correct)==row['actual']and int(possible)==row['known']
            assert t['name']==row['form']and t['j']==row['root']
            if row['section']=='main'and possible:ctr.update(n=1,all=whole,optimal=int(correct),choice=int(true_best[armno]==max(true_best)))
            stored+=1
        summarized=next(v for v in readtab('latent-deployment')if v['arm']==arm and v['section']=='main')
        assert [int(summarized[k])for k in ('n','entire','actual','choice')]==[ctr[k]for k in ('n','all','optimal','choice')]
        accounts[arm]=ctr
    events=table('latent-raw',pairs)
    summary=dict(rows=stored,roots=len(cases),nodes=total,commands=sum(z['n']for z in pairs),pairs=len(pairs),ledger=events,accounts=accounts)
    put('latent-verified.json',summary)
    print({r:v for r,v in summary.items() if r!='accounts'})
if __name__=='__main__':
    with job('latent-independent'):main()
