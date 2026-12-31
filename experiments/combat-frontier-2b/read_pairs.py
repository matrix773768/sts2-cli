"""Reconstruct matched variance from a local archive using only Python 3.10+."""
import csv,gzip,hashlib,io,math,statistics,sys,zipfile
from collections import defaultdict
from pathlib import Path

def near(a,b):
    assert math.isclose(float(a),float(b),rel_tol=1e-8,abs_tol=1e-8),(a,b)
def moments(x,y):
    # A different calculation from the producer. Use the variance of actual differences.
    f=statistics.variance
    a,b,c=f(x),f(y),f([i-j for i,j in zip(x,y,strict=True)])
    return a,b,(a+b-c)/2,c
def validate(archive):
    assert __debug__
    def table(name):
        raw=file.read(name)
        if name.endswith('.gz'):raw=gzip.decompress(raw)
        return list(csv.DictReader(io.StringIO(raw.decode('utf8'))))
    with zipfile.ZipFile(archive)as file:
        checks=file.read('SHA256SUMS').decode().splitlines()
        assert len(set(file.namelist()))==len(file.namelist())==len(checks)+1
        for line in checks:
            h,k=line.split('  ',1)
            assert hashlib.sha256(file.read(k)).hexdigest()==h
        n=int(file.read('COLUMNS').strip())
        spans=dict(head=(0,32),later=(32,n),both=(0,n))
        methods=['own','plain','pool','big']
        opts=table('MATCH-OPTIONS.csv')
        assert len(opts)==401 and len({p['donor']for p in opts})==17
        ids={(int(p['j']),int(p['position'])):int(p['index'])for p in opts}
        by={(int(p['j']),int(p['position'])):p['donor']for p in opts}
        assert len(ids)==401
        vars0=defaultdict(list);times=defaultdict(int);aux=defaultdict(list)
        tickets={};seq=0
        unscored=defaultdict(int)
        gaps={(int(p['j']),int(p['position']),int(p['column']))for p in table('UNSCORED-MISSING.csv')}
        observed=set()
        for j in range(47):
            z=table(f'paired/aligned{n}-{j:02}.csv.gz')
            c=table(f'paired/control-{j:02}.csv.gz')
            size=sum(u==j for u,i in ids)
            assert len(z)==192*size and len(c)==96*size
            tail=table(f'paired/unscored-{j:02}.csv.gz')
            assert len(tail)==(96-n)*size
            for ix,r in enumerate(tail):
                k,i=divmod(ix,size);k+=n
                ref=tail[ix-i]
                for field,value in z[192*i+k].items():
                    if not field.startswith('T'):assert value==r[field]
                assert r['eligible']=='0'
                status='missing'if r['T']==''else 'no_anchor'if ref['T']==''else 'complete'
                assert r['status']==status
                unscored[status]+=1
                if status=='missing':observed.add((j,i,k))
                else:assert int(r['T_ns'])>0
                if status=='complete':assert int(r['T'])-int(ref['T'])==int(r['T_delta'])
                else:assert r['T_delta']==''
            for i in range(size):
                block=z[i*192:i*192+192]
                ctrl=c[i*96:i*96+96]
                for k,r in enumerate(block):
                    assert [int(r[key])for key in ('j','position','column','index')]==[j,i,k,ids[j,i]]
                    assert tickets.setdefault(k,r['ticket'])==r['ticket']
                    assert (r['T']=='')==(k>=n)
                    for m in methods+(['T']if k<n else []):
                        assert int(r[m])-int(z[k][m])==int(r[m+'_delta'])
                        assert int(r[m+'_ns'])>=0
                for k,r in enumerate(ctrl):
                    assert [int(r[key])for key in ('j','position','column','index')]==[j,i,k,ids[j,i]]
                    near(float(r['raw'])-float(c[k]['raw']),r['gap'])
                for phase,(lo,hi)in spans.items():
                    for m in methods+['T']:
                        times[phase,m]+=sum(int(r[m+'_ns'])for r in block[lo:hi])
                    if i:
                        for m in methods:
                            x,y=([int(r[t+'_delta']) for r in block[lo:hi]]for t in ['T',m])
                            vars0[phase,m].append(moments(x,y))
                if i:
                    seq+=1
                    for nc,m in ((96,'direct'),(24,'direct'),(24,'step'),(24,'next_fix'),(24,'terminal')):
                        x=[float(r['gap'])for r in ctrl[:nc]]
                        y=[float(r[m])-float(c[k][m])for k,r in enumerate(ctrl[:nc])]
                        aux[nc,m].append((by[j,i],moments(x,y)))
        assert len(set(tickets.values()))==192 and seq==354 and gaps==observed
        print('unscored',dict(unscored))
        for p in table(f'MATCH{n}-COST.csv'):
            near(times[p['phase'],p['m']]/1e9,p['seconds'])
        for p in table(f'MATCH{n}-CORR.csv'):
            if p['scope']!='gap'or p['label']!='all':continue
            a,b,c,d=map(statistics.mean,zip(*vars0[p['phase'],p['m']]))
            for val,key in zip([a,b,c,d,c/math.sqrt(a*b)],['var_T','var_POR','cov','var_difference','rho']):
                near(val,p[key])
            if p['m']in ('own','plain'):print(p['phase'],p['m'],'rho',round(c/math.sqrt(a*b),5),'Vdiff',round(d,5))
        for p in table('AMPLITUDE.csv'):
            key=int(p['columns']),p['mode']
            if p['level']!='pair'or key not in aux:continue
            z=aux[key]
            a,b,c,d=map(statistics.mean,zip(*(v for donor,v in z)))
            fit=c/b
            err=[]
            for unit in sorted(set(u for u,_ in z)):
                learn=[v for donor,v in z if donor!=unit]
                r=sum(v[2]for v in learn)/sum(v[1]for v in learn)
                err.extend(q-2*r*w+r*r*v for donor,(q,v,w,_)in z if donor==unit)
            for val,k in [(c/math.sqrt(a*b),'rho'),(fit,'slope'),(d,'raw_subtract'),
                          ((1-fit)**2*b,'amplitude_penalty'),(statistics.mean(err)/a,'held_ratio')]:
                near(val,p[k])
            print(key,'unit',round(d/a,5),'held',round(statistics.mean(err)/a,5))
        print('verified',seq,'challengers',n*len(opts),'matched rows and',96*len(opts),'control rows')
if __name__=='__main__':validate(Path(sys.argv[1]))
