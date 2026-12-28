"""Validate interval enclosures against the independent all-hand walk and frozen receipts."""
from matron_report import *
def main(mode='peek',names='Leaf,Press,Rotate,Long'):
    arms=[(a,'mat-long'if a=='Long'else'mat-safe')for a in names.split(',')]
    x=check(arms)
    sums=x['SUM'][1:];steps=[q for q in x['STEP']if q['arm']!='Oracle']
    d,w,r=fields(get('ml5/oracle22.gz')['rows'],'FINAL')[0]
    for y,(a,where)in zip(sums,arms,strict=True):
        assert y['w']<=y['w']+y['open_w']<=w
        f=OUT/'mat-pass'/a/'receipt.json'
        if f.exists():
            z=get(f);dv,u,h=fields(z,'FINAL')[0]
            assert d==dv and y['w']<=u<=y['w']+y['open_w'] and y['r']<=h<=y['r']+60*y['open_w']
            assert y['paid_lo']<=60-h/d<=y['paid_hi']
            assert y['cost_lo']<=188-(128*u+h)/d<=y['cost_hi']
            calls=sum(s[3]for s in fields(z,'F'))
            assert y['queries']<=calls
            y.update(full_w=u,full_r=h,full_q=calls,saved=1-y['queries']/calls)
    if mode=='table':
        table('MATRON-BOUND.csv',sums);table('MATRON-BOUND-STEP.csv',steps)
    if mode=='verify':
        for f,v in [('MATRON-BOUND.csv',sums),('MATRON-BOUND-STEP.csv',steps)]:
            a=list(csv.DictReader((DOC/f).open(encoding='utf8')))
            assert len(a)==len(v)
            for row,y in zip(a,v):
                assert all(row[k]==str(z)for k,z in y.items())
if __name__=='__main__':main(*sys.argv[1:])
