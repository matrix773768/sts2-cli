"""Commit enrollment and methods before registration. No outcome filter."""
from contest import *
CELLS={'1Elite':7,'1Boss':8,'2Elite':4,'2Boss':6,'2Normal':4,'2Weak':1}
def sample():
    g=get('roles.json')['groups']['h']
    basis={c:[r for r in g.values()if r['cell']==c]for c in CELLS}
    assignment={}
    def place(slot,seen):
        for r in sorted(basis[slot[0]],key=lambda r:sha(orjson.dumps(['res-347',slot,r['id']]))):
            i=r['donor']
            if i in seen:continue
            seen.add(i)
            if i not in assignment or place(assignment[i][0],seen):
                assignment[i]=(slot,r)
                return True
        return False
    for c,n in CELLS.items():
        for j in range(n):assert place((c,j),set()),(c,j)
    rows=sorted([r for _,r in assignment.values()],key=lambda r:sha(orjson.dumps(['order',r['id']])))
    assert Counter(r['cell']for r in rows)==CELLS and len({x['i']for x in rows})==30
    assert len({r['prefix']for r in rows})==30
    assert not ({r['donor']for r in rows}&{r['donor']for r in development()})
    short=[next(g[k]for k in sorted(g)if g[k]['cell']==c)for c in ('1Weak','1Normal')]
    assert all(r['i']not in [x['i']for x in development()]for r in short)
    return rows,short
def locked():
    verify()
    f=get('freeze.json')
    for k,v in f['files'].items():assert digest(OUT/k)==v,k
    for k,v in f['code'].items():assert digest(HOME/k)==v,k
    assert f['terms']==digest(DOC/'LOCK.md')
    assert compileplan.binary('r3')==f['binary']
    assert sample()==(f['rows'],f['native'][len(f['rows']):])
    return f
def pace():
    trials=[]
    for i,r in enumerate(first16()):
        q=get(runpath('pace',r['id']))
        v=get(runpath('pace',r['id'],True))
        assert q['order']==v['order'][::-1]
        for m,y in q['runs'].items():
            z=y['result']
            trials.append(dict(id=r['id'],donor=r['i'],method=m,ms=y['ns']/1e6,reverse=v['runs'][m]/1e6,
                win=int(z['won']),hp=z['settled'],u=z['settled']+46*z['won'],drink=z['drink']))
    export('PACE.csv',trials)
    return trials
def sealplan(x,y):
    verify();guard(True)
    assert git('rev-parse','HEAD')==HEAD and not git('diff','--cached','--name-only')
    assert get('roles.json')==rolebook_r()
    rows,short=sample()
    t=pace()
    extra=lambda n:dict(extra=int(n))
    methods=dict(P={},T={},one=dict(rule=rulepick('cost','one')),whole=dict(rule=rulepick('cost','whole')),
        X=extra(x),Z=extra(y))
    for n in (8,24,48):
        if extra(n) not in methods.values():methods['x'+str(n)]=extra(n)
    paths=['start.json','roles.json','mechanism.json','revised.json','cal.json','prestudy-r2.json',
        'prestudy-r3.json','build/r3/pin.json','build/r3/input.json']
    f=dict(at=now(),rows=rows,native=rows+short,columns=8,rule=methods['one']['rule'],arms=methods,
        pace=digest(DOC/'PACE.csv'),files={k:digest(OUT/k)for k in paths},terms=digest(DOC/'LOCK.md'),
        head=HEAD,code=code(),binary=compileplan.binary('r3'),clock=watch(),
        roles='h historical DEV, one per donor, two separate shorts',
        ref=ten.get('freeze.json')['cfg'],bootstrap=[342731,8192])
    info(save('freeze.json',f),len(locked()['rows']))
if __name__=='__main__' and len(sys.argv)>1:sealplan(*sys.argv[1:])
elif __name__=='__main__':
    a,b=sample()
    info(len(a),Counter(r['cell']for r in a),len(b))
