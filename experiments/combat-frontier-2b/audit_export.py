"""Cross-check the per-candidate tables directly from the closed ZIP. No game imports."""
import csv
import gzip
import hashlib
import io
import json
import math
import statistics as st
import zipfile
from pathlib import Path

def check(row, **expect):
    for field, value in expect.items():
        field_ok = row[field] == '' if value is None else math.isclose(
            float(row[field]), value, abs_tol=1e-8, rel_tol=1e-9)
        assert field_ok, (row, field, value)

def moments(x, y):
    vx, vy = st.variance(x), st.variance(y)
    c = st.covariance(x, y)
    r = st.correlation(x, y) if vx and vy else None
    return vx, vy, c, r, (c/vy if vy else None), st.variance(a-b for a, b in zip(x,y,strict=True))

def audit(z):
    def table(name):
        data = z.read(name)
        if name.endswith('.gz'):
            data = gzip.decompress(data)
        return list(csv.DictReader(io.StringIO(data.decode('utf-8'))))

    opts = table('MATCH-OPTIONS.csv')
    order = [(int(r['j']),int(r['position']),int(r['index'])) for r in opts]
    assert len(set(order)) == len(order) == 401
    spans = {'head': (0,32), 'later': (32,49), 'both': (0,49)}
    modes = ('own','plain','pool','big')
    comparison = {(p,m): table(f'MATCH49-{p.upper()}-{m.upper()}.csv') for p in spans for m in modes}
    controls = table('AMPLITUDE-PAIRS.csv')
    by_key = {(int(r['j']),int(r['position']),int(r['index']),r['method'],int(r['columns'])):r for r in controls}
    assert len(controls) == len(by_key) == 4 * 354
    assert all(len(t)==401 for t in comparison.values())
    count = used = n = 0
    for j in range(47):
        data = table(f'paired/aligned49-{j:02d}.csv.gz')
        control = table(f'paired/control-{j:02d}.csv.gz')
        for jj,i,idx in order:
            if jj!=j:
                continue
            check(opts[n], T=int(i==0))
            for phase,(lo,hi) in spans.items():
                target = data[192*i+lo:192*i+hi]
                anchor = data[lo:hi]
                for m in modes:
                    r = comparison[phase,m][n]
                    t, cheap = [[int(u[k]) for u in target] for k in ('T',m)]
                    x,y = [[int(a[k])-int(b[k]) for a,b in zip(target,anchor,strict=True)] for k in ('T',m)]
                    v,w,c,corr,slope,d = moments(x,y)
                    check(r, j=j,position=i,index=idx,mean_T=st.mean(t),mean_POR=st.mean(cheap),
                          gap_T=st.mean(x),gap_POR=st.mean(y),mean_difference=st.mean(x)-st.mean(y),
                          T_ms=st.mean(int(a['T_ns']) for a in target)/1e6,
                          POR_ms=st.mean(int(a[m+'_ns']) for a in target)/1e6,
                          var_T=v,var_POR=w,cov=c,rho=corr,var_difference=d,var_sum=v+w,
                          slope=slope,fit_var=v-c*c/w if w else v)
                    count+=1
            if i:
                for mode,columns in [('direct',96),('direct',24),('step',24),('terminal',24)]:
                    rec = by_key[j,i,idx,mode,columns]
                    x,y = [[float(control[96*i+k][key])-float(control[k][key]) for k in range(columns)]
                           for key in ('raw',mode)]
                    v,w,c,corr,slope,d = moments(x,y)
                    check(rec,raw=v,control=w,cov=c,rho=corr,coef=slope,adjusted=d)
                    used+=1
            n+=1
    assert n==401 and count==4812 and used==1416
    groups = 0
    for row in table('MATCH49-CORR.csv'):
        if row['scope']!='gap':
            continue
        s = comparison[row['phase'],row['m']]
        keep = [r for r,opt in zip(s,opts,strict=True) if int(r['position']) and row['label'] in ('all',opt['cell'])]
        a,b = [[float(r[key]) for r in keep] for key in ('gap_T','gap_POR')]
        check(row,n=len(a),rho_across=st.correlation(a,b),sign=sum(x*y<0 for x,y in zip(a,b,strict=True)))
        groups+=1
    assert groups==72
    print('verified',count,'candidate rows,',used,'control rows and',groups,'grouped correlations')

if __name__=='__main__':
    assert __debug__
    repo = Path(__file__).resolve().parents[2]
    rec = json.loads((repo/'docs/combat-frontier-2b/PAIR-PACK.json').read_text('utf8'))
    path = repo.parent / rec['path']
    assert hashlib.sha256(path.read_bytes()).hexdigest()==rec['sha256']
    with zipfile.ZipFile(path) as z:
        audit(z)
