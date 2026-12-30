"""Cold reconstruction from legal transition tables and booked work only."""
from envss import *
import runpy
import copy
def check_orders():
    demo=runpy.run_path(str(HOME/'route_demo.py'),run_name='local_demo')
    counts=Counter()
    examples=[]
    for file in sorted((OUT/'order/sufHeld').glob('*.gz')):
        z=read(file)
        p=OUT/'barrier/localH'/file.name
        assert z['hash']==digest(p)
        old=read(p)
        for a,b in zip(z['arms'],old['arms'],strict=True):
            assert a['j']==b['j']and a['path']==b['path']and b['full']
            rows=[]
            counts['laws']+=1
            for e in b['rows']:
                y=e[4]
                if y['terminal']:row=None
                else:
                    row=dict(rows=y['rows'],hand=y['pub']['h'])
                    assert y['work']['checks']==len(row['rows'])
                    counts['edges']+=len(row['rows'])
                rows.append([e[2],row])
            assert abs(sum(r[0]for r in rows)-1)<1e-8
            law=demo['prepare'](rows)
            cases={}
            for rep,n,m,ns,calls,plans,diff in a['rows']:
                assert cases.setdefault((n,m),[calls,plans])==[calls,plans]
            assert len(cases)==18
            for (n,m),exp in cases.items():
                w,actions,denied=demo['batch'](law,n,m)
                assert [w,actions]==exp,(file.stem,a['j'],n,m)
                counts['hand_trials']+=len(w)
                counts['comparisons']+=1
                counts['charged']+=sum(w)
                if m==2:
                    counts['denied_'+str(n)]+=len(denied)
                    counts['mass_'+str(n)]+=sum(rows[i][0]for i in denied)
            for key,j,k,t in [('w0062Boss-10',2,4,10),('w0072Boss-2',1,8,5)]:
                if (file.stem,a['j'])==(key,j):
                    examples.append(dict(key=key,action=j,cap=k,target=t,rows=rows,
                                    expected=[cases[k,m]for m in range(3)]))
    assert len(examples)==2 and counts['laws']==654 and counts['edges']==535009
    demo['run'](examples)
    error=copy.deepcopy(examples)
    error[0]['expected'][0][0][0]+=1
    try:demo['run'](error)
    except AssertionError:counts['rejected']=1
    else:raise AssertionError('damaged example')
    export('ROUTE_EXAMPLE.json',orjson.dumps(examples)+b'\n')
    rec=dict(report=counts,sample=digest(DOC/'ROUTE_EXAMPLE.json'))
    if (OUT/'verify/guardcheck.json').is_file():assert get('verify/guardcheck.json')==rec
    else:save('verify/guardcheck.json',rec)
    info(rec)
if __name__=='__main__':check_orders()
