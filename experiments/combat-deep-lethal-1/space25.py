"""Rebuild P / width attainability and actual execution from conditioned native receipts."""
from finite25 import *
def run_trials(labels):
    rows=[]
    for tag in labels:
        p=D/tag;s=read(p/'start.json');src=D/s['tag']
        assert fh(src/'catalog.json')==s['root']
        for (m,v),x in zip(walk(p),s['items'],strict=True):
            f=p/'actual'/x['path'];assert v['file']==f.name and v['digest']==fh(f)
            a=read(f);assert a['case']==x and not any(x['unresolved'])
            u,t=load_case(src,x);assert t.upper==t.best[0]
            row=dict(case=x,source=s['tag'],tag=tag,m=m,n=t.n,w=t.upper,hp=t.best[1],entry=u['P']['submission']['public']['board']['hp'])
            for k,ys in a['arms'].items():
                z=profile(u[k],t);ends=[];immediate=[];rules={}
                for h,y in enumerate(ys):
                    assert h==y['h']
                    w=y['receipt']['world'];at=u['case']['at'];tape=w['tape'][at:]
                    assert w['night'][at]==u[k]['submission']['public']and not w['por']['counts'][0]
                    assert tape[:len(z['initial'])]==z['initial']
                    for j,i in enumerate(tape):assert i==rules.setdefault(sig([w['night'][at:at+j+1],tape[:j]]),i)
                    b=t
                    for j in tape:
                        if b.code is not None:break
                        if j not in b.edges:assert b.labels[j]=='EndTurn'and b.turn>t.turn;break
                        b,=[c for c in b.edges[j]if (1<<h)&c.mask]
                    assert (b.code or 0)==y['hp'] and y['hp']>=0
                    battle,=w['settled']
                    assert w['tape']==[q[1]for q in battle['actions']] and (not y['hp'] or battle['hp']==y['hp'])
                    ends.append(battle['hp']);immediate.append(y['hp'])
                assert len(ends)==t.n
                z.update(end=ends,timed=immediate,p=sum(i>0 for i in immediate),optimal=sum(immediate)==t.best[1]and sum(i>0 for i in immediate)==t.upper)
                assert z['p']<=t.upper
                if z['p']==t.upper:assert sum(immediate)<=t.best[1]
                row[k]=z
            rows.append(row)
    return rows
def classify(r):
    if r['case']['k']==0:return 'S1' if r['w']else 'S1-excluded'
    return 'S2'if r['w']==r['n']else 'S3' if r['w']else 'S2-excluded'
def summarize(rows):
    out={}
    for lvl in ('S1','S2','S3','S1-excluded','S2-excluded'):
        g=[r for r in rows if classify(r)==lvl]
        if not g:continue
        stats=dict(n=len(g),roots=len({r['case']['i']for r in g}),groups=len({r['m']for r in g}),worlds=sum(r['n'] for r in g),
          refp=statistics.fmean(r['w']/r['n']for r in g),refhp=statistics.fmean(r['hp']/r['n']for r in g))
        for k in ('P','W'):
            def paid(r):return statistics.fmean(r[k]['end'])
            stats[k]=dict(pool=sum(r[k]['pool']==[r['w'],r['hp']]or r[k]['pool']==(r['w'],r['hp'])for r in g),
              commit=sum(tuple(r[k]['chosen'][:2])==(r['w'],r['hp'])for r in g),success=sum(r[k]['p']==r['w']for r in g),
              optimal=sum(r[k]['optimal']for r in g),rate=statistics.fmean(r[k]['p']/r['n']for r in g),
              hp=statistics.fmean(map(paid,g)),deaths=sum(r[k]['end'].count(0)for r in g),
              missed=sum(not r[k]['optimal']and r['hp']/r['n']>paid(r)for r in g))
        out[lvl]=stats;print(lvl,len(g),*[round(stats[k]['rate'],3)for k in ['P','W']],stats['P']['pool'],stats['P']['commit'],stats['P']['optimal'],*[round(x,3)for x in (stats['refhp'],stats['P']['hp'],stats['W']['hp'])])
    return out
if __name__=='__main__':
    dst=D/sys.argv[1];dst.mkdir(exist_ok=True)
    rows=run_trials(sys.argv[2:])
    record(dst/'baseline.gz',rows)
    record(dst/'space.json',dict(audit=fh(Path(__file__)),data=fh(dst/'baseline.gz'),summary=summarize(rows),sources={x:fh(D/x/'done.json')for x in sys.argv[2:]}))
