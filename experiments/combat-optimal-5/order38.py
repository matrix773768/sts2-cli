from stencil5 import *
import neutralreport5 as ordered
from fractions import Fraction as F
def study():
    # Read the published joins once, preserving interval endpoints.
    enable()
    rows={}
    for sheetname in ('CASCADE-MENU','NEUTRAL'):
        for q in csv.DictReader((DOC/(sheetname+'.csv')).open()):
            key=q['attack'],q['white']
            old=rows.get(key)
            val=F(q['lower']),F(q['upper'])
            if old:assert old[0]<=val[0]<=val[1]<=old[1]
            rows[key]=val
    assert len(rows)==887
    report=[]
    for nm in LAST:
        k=w.name(w.SKIP,nm);f=w.context(w.SKIP,nm);arr=[]
        d=J/f'reach/stencil/{k}'
        assert (d/'end.json').exists()
        for p in sorted(d.glob('*/result.json')):
            z=evidence5.norm(p)
            assert z['root']==sha(raw(f))
            if z['signature']:assert hashfile(p.parent/read(p)['file'])==z['signature']
            arr.append(z)
        c=evidence5.combine(arr)
        report.append(dict(card=nm,**c))
        assert c['proof']=='equal'
        rows[w.SKIP,nm]=(F(c['lower']),F(c['upper']))
    sheet('SEVEN',report)
    log=[];detail=[]
    for order in ('AC','CA'):
        for relax in (0,1):
            (l,x),(u,y)=[ordered.fold(rows,order,j,relax)for j in (0,1)]
            assert l<=u
            log.append(dict(order=order,relaxed=relax,choices=len(rows),physical=5456*20825,lo=float(l),hi=float(u),
                lower=str(l),upper=str(u),gap=float(u-l)))
            detail.append(dict(order=order,relaxed=relax,lower=x,upper=y))
            print(order,relax,float(l),float(u),now(),flush=True)
    sheet('ORDER38',log);publish('ORDER38-PROOF.json',detail)
if __name__=='__main__':study()
