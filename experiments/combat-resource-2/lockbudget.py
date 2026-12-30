"""Frozen enrollment before looking at any main-world opportunities."""
from racebudget import *
CELLS={'1Elite':7,'1Boss':9,'2Elite':3,'2Boss':9,'2Normal':4}
def sample():
    g=get('roles.json')['groups']['test']
    basis={c:[r for r in g.values()if r['cell']==c]for c in CELLS}
    assignment={}
    def place(slot,seen):
        for r in sorted(basis[slot[0]],key=lambda r:sha(orjson.dumps(['r2-608',slot,r['id']]))):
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
    assert Counter(r['cell']for r in rows)==CELLS and len({x['i']for x in rows})==32
    assert len({r['prefix']for r in rows})==32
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
    assert buildbudget.binary('b3')==f['binary']
    assert sample()==(f['rows'],f['native'][len(f['rows']):])
    return f
def freeze(main,simple,limit,extra,n):
    verify();guard(True)
    assert git('rev-parse','HEAD')==HEAD and not git('diff','--cached','--name-only')
    assert get('roles.json')==roster()
    rows,short=sample()
    methods=dict(P={},T={},R=active(main,8,int(limit)),W=active(simple,8,int(limit)),X=dict(extra=int(extra)))
    for i in (8,24):
        if i!=int(extra):methods['X'+str(i)]=dict(extra=i)
    if simple!='wide':methods['ordinary']=active('wide',8,int(limit))
    paths=['start.json','roles.json','mechanism.gz','revision.gz','visible.json','build/b3/pin.json','build/b3/input.json']
    paths+=[runpath('pace',r['id'],rev)for r in settings('pace')[0]for rev in [False,True]]
    d=dict(at=now(),rows=rows,native=rows+short,columns=int(n),styles=list(dict.fromkeys([main,simple,'wide'])),arms=methods,
        files={k:digest(OUT/k)for k in paths},terms=digest(DOC/'LOCK.md'),
        head=HEAD,code={k:v for k,v in code().items() if k in {
          '.gitattributes','job.py','budgetenv.py','buildbudget.py','funding.py','reserve.rs',
          'shortlist.rs','matchcost.rs','budgetport.py','devbudget.py','entrybudget.py',
          'measurebudget.py','racebudget.py','branchbudget.py','lockbudget.py'}},
        binary=buildbudget.binary('b3'),clock=watch(),
        roles='32 historical DEV donors e. Two additional short battles outside primary estimates.',
        ref=ten.get('freeze.json')['cfg'],bootstrap=[342731,8192])
    info(save('freeze.json',d),len(locked()['rows']))
def register(lane,total):
    f=locked()
    with closing(Connection('b3'))as h:
        for i,r in enumerate(f['rows']):
            if i%int(total)!=int(lane):continue
            key=f"registered/{r['id']}.gz"
            if (OUT/key).exists():continue
            y=h.run(r,dict(rule=DEFAULT))
            # Uses availability of transfers before any independent outcome,
            # never prices, acceptances or any actual continuation.
            mid=next((t['at']for t in trials(y)if t['at']>0 and t['source']is not None),None)
            cases=[case(r,y,j,f['styles'])for j in [0,mid]if j is not None]
            save(key,orjson.dumps(dict(cases=cases,shadow=y)))
            info(r['id'],[t['at']for t in cases])
def registerlock():
    f=locked();cases=[];links={}
    for r in f['rows']:
        k=f"registered/{r['id']}.gz"
        q=get(k)
        assert q['cases'][0]['r']==r
        cases+=q['cases'];links[k]=digest(OUT/k)
    tickets=[ticket(g['r'],j,'scored:'+str(g['at']))for g in cases for j in range(f['columns'])]
    assert len(tickets)==len(set(tickets))
    info(len(cases),Counter(m for g in cases for m in g['index']),sum(bool(g['index'])for g in cases),
        save('scored.gz',orjson.dumps(dict(cases=cases,links=links,count=f['columns'],tag='b3',freeze=digest(OUT/'freeze.json'),
            tickets=sha(orjson.dumps(tickets)),at=now()))))
if __name__=='__main__':
    op,*args=sys.argv[1:]
    if op=='run':lanes(3,'register')
    elif op=='dry':info(len(sample()[0]))
    else:globals()[op](*args)
