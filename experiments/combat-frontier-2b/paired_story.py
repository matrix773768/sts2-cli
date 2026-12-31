"""Reconstruct the same complete commitments at extrema. No selection by future hand."""
from sentinel import *
def replay():
    check()
    total=[];series=[]
    spec=data('recheck/final.gz')
    with closing(port.Paired())as probe:
        for g in spec['cases']:
            j=g['j']
            if j not in (24,66,96)or 'own'not in g['methods']:continue
            for slot,m in [(0,'T'),(g['methods']['own'],'own')]:
                table=[]
                for k in range(spec['n']):
                    source,rec=read_receipt('final',g['name'],k)
                    assert source=='frozen'and ticket('final',g,k)==rec['ticket']
                    y=rec['runs'][slot];assert y['tape'][:g['at']+len(g['paths'][slot])]==g['prefix']+g['paths'][slot]
                    seq=port.frames(g['r'],rec['ticket'],y['tape'],probe,g['at'])
                    assert not audit(seq,y)
                    curves={};terms={}
                    for i,x in enumerate(seq[:-1]):
                        b=x['board'];turn=b['turn']
                        curves.setdefault(turn,dict(hp=b['hp'],targets=sum(t['hp']>0 for t in b['enemies']),
                            remaining=sum(max(0,t['hp'])for t in b['enemies']),left=max(b['enemies'][0]['hp'],0),
                            power=int(any(x[0]=='Aggression'for x in b['powers']))))
                    t=max(curves)
                    life=y['settled'];win=int(y['won'])
                    table.append(dict(col=k,j=j,m=m,hp=life,win=win,turns=t,paid=y['paid'],drink=y['drink']))
                    for r in range(1,13):
                        if r in curves:
                            row=dict(j=j,m=m,t=r,col=k,live=1,finished=0,death=0,**curves[r])
                        else:
                            assert r>t
                            row=dict(j=j,m=m,t=r,col=k,live=0,finished=win,death=1-win,hp=life,targets=0,remaining=0,left=0,power=0)
                        series.append(row)
                total.extend(table)
                print(j,m,mean(s['hp']for s in table),sum(s['win']for s in table),mean(s['turns']for s in table),flush=True)
    assert len(total)==576
    out=[]
    for j in (24,66,96):
        for m in ['T','own']:
            for t in range(1,13):
                q=[z for z in series if z['j']==j and z['m']==m and z['t']==t]
                assert len(q)==96
                w=[v for v in q if v['live']]
                out.append(dict(j=j,m=m,t=t,live=len(w),wins=sum(v['finished']for v in q),loss=sum(v['death']for v in q),
                                **{k:mean(v[k]for v in w)if w else '' for k in ('hp','targets','remaining','left','power')}))
    save(DOC/'STORY-AVERAGES.csv',out)
    save(DOC/'STORY-PAIRS.csv',total)
if __name__=='__main__':replay()
