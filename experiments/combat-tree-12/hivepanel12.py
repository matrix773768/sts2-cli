"""Lock the incremental compact domain separately. No previous results spliced."""
from hivepack12 import *
import panel12 as panel
import verify12
import correction12
api=inputs()
DIR=OUT/'hive'
LOCK6='841b3f1bf39a814f7d5dc0ad4187446f323fc56f37d42803c0c100f3c28aad33'
SCRIPT7=('hive12.rs','hive12.py','hivepanel12.py','hivepack12.py')
def pin7(tag,check=False):
    verify()
    assert tag==TAG7 and digest(OUT/'repair/freeze.json')==LOCK6
    q=correction12.binds('b6')
    assert q==get('repair/freeze.json')['binds']
    p=ROOT7/tag
    meta=read(p/'pin.json')
    assert meta['model']==q['model']
    assert meta['exe']==digest(p/'tree9.exe') and meta['input']==digest(p/'inputs.json')
    assert '77 passed; 0 failed' in (OUT/RULE7/'tests.txt').read_text()
    if check:
        prev=get('repair/build/b6/inputs.json')
        actual=read(p/'inputs.json')
        assert prev['rules']==actual['rules']
        for section,name in [('rules','rules'),('src','source')]:
            for file,hash_ in actual[section].items():assert hash_==digest(ROOT7/name/file)
        assert actual['args'][:-1]==prev['args'][:-1]
        assert (NEW/'source/Cargo.toml').read_text().replace(NEW.as_posix(),ROOT7.as_posix())==(ROOT7/'source/Cargo.toml').read_text()
        assert set(actual['src'])-set(prev['src'])=={'engine/hive12.rs'}
        diffs={k for k,v in prev['src'].items() if actual['src'][k]!=v}
        assert diffs=={'Cargo.toml',*['engine/'+k+'.rs'for k in ('lib','actions','forced','enemies','health','position','chance')]}
        assert all(sha(t.encode())==digest(OUT/RULE7/k)for k,t in src().items())
        assert all(digest(ROOT7/'source'/k)==digest(OUT/RULE7/k) for k in src() if k.startswith('engine/'))
        assert oldmath.inputs()==get('start.json')['assets']
    return dict(q,code=dict(q['code'],**{n:digest(HOME/n)for n in SCRIPT7}),exe=meta['exe'],build=digest(p/'pin.json'),
        compiler=meta['input'],pack=digest(OUT/RULE7/'pin.json'))
class Unified(Live):
    def __init__(self,tag):
        assert tag==TAG7
        prepare(RULE7)
        live.BUILD=ROOT7
        super().__init__(tag)
        observe(self)
def pretest():
    f=verify12.tests
    types.FunctionType(f.__code__,dict(vars(verify12),Live=Unified,binding=pin7))(TAG7,'hivecheck')
def pilot():
    """Reconstruct each admitted development opening and check the full joined run."""
    from coldread8 import physical_replay
    pin7(TAG7,True)
    rows=[]
    with closing(Unified(TAG7))as lab,closing(api.pv.Verify())as v:
        for r in get('hive/scan3.json')['records']:
            if r['bars']:continue
            c,j=r['cell'],r['j']
            old=get(f'hive/c4/{c}-{j}.gz')['math']
            z=api.pv.from_p2(v.probe,'dev',r['pair'])
            req=api.hdr(z['prefix'])
            a=lab.run(req)
            assert a['status']=='complete' and a['result']['arm']=='M'
            u=a['result']
            assert all(old[k]==u['math'][k] for k in ('tape','paid','codes','law','settled'))
            v.independent(z,u)
            assert physical_replay(v.probe,req,u)==z['frame']
            counts=verify12.validate(a)
            rows.append(dict(cell=c,j=j,enc=r['enc'],hp=u['settled'],actions=len(u['tape']),counts=counts,
                         hash=save(f'hive/dev/{c}-{j}.gz',orjson.dumps(a))))
    assert len(rows)==10
    info('dev',len(rows),save('hive/pilot.json',dict(rows=rows,exe=digest(ROOT7/TAG7/'tree9.exe'))))
def freeze():
    q=pin7(TAG7,True)
    assert not git('diff','--cached','--name-only') and len(ordered())==4352
    assert get('hive/pilot.json')['exe']==q['exe']==get('tests/b7.json')['code']
    assert all(get('tests/b7.json')['reject'].values())
    info('extension lock',save('hive/freeze.json',dict(at=now(),tag=TAG7,binds=q,parent=LOCK6,
        ref=digest(OUT/'repair/review.gz'),pilot=digest(DIR/'pilot.json'),tests=digest(OUT/'tests/b7.json'),
        policy='Repeat both panels with all room types, no routing or gap repair. Same tests as b6. No score-based choice.')))
def locked7():
    z=get('hive/freeze.json')
    assert z['parent']==LOCK6 and z['binds']==pin7(TAG7)
    return TAG7,digest(DIR/'freeze.json')
def lane(i,n):
    engine=types.FunctionType(panel.lane.__code__,dict(vars(panel),locked=locked7,OUT=DIR,Live=Unified,
         get=lambda k:get('hive/'+k),save=lambda k,a:save('hive/'+k,a)))
    return engine(i,n)
def run(n):
    locked7()
    types.FunctionType(panel.run.__code__,dict(vars(panel),lane=lane))(n)
if __name__=='__main__':
    {'test':pretest,'pilot':pilot,'freeze':freeze,'run':lambda:run(int(sys.argv[2]))}[sys.argv[1]]()
