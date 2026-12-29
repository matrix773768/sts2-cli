"""Fresh native restores, original P, FULL receipts and separate cold replay."""
from lock import *
assert Path(sys.modules['panel'].__file__).resolve()==HOME/'panel.py'
sys.modules.pop('panel')
sys.path[:]=[p for p in sys.path if Path(p).resolve()!=HOME]
import random
from contextlib import ExitStack
import verifyfight8 as pv
import ast
reader=HOME.parent/'combat-tree-8-night/coldread8.py'
tree=ast.parse(reader.read_text('utf8'))
tree.body=[f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name in ('settlement','physical_replay')]
cold=types.ModuleType('cold')
cold.g=pv.g
exec(compile(tree,str(reader),'exec'),vars(cold))
pv.ac.OUT=pv.h.OUT=OUT
def fights():
    return [r for r in panel('confirm')if r['cell'][1:]in ('Elite','Boss')]
def game(r,v):
    z=pv.from_p2(v.probe,'dev',(r['i'],r['j']))
    req=pv.hdr(z['prefix'])
    assert req==request(r)
    return z,req
def run(h,v,b,q,name):
    guard()
    if name=='P':return v.original(b)
    mode,cap=ARMS[name]
    host=h['a4'if name=='archive'else'next']
    t=pv.stamp();x=host.ask(**q,draw=mode,fuel=cap);cost=pv.duration(t,pv.stamp())
    x.update(whole=cost['wall'],cpu=cost['cpu'],arm=name)
    if 'gap'in x:return x
    assert x['tape']==[s['a']for s in x['rows']]
    x['settled']=x['hp']
    v.independent(b,x)
    return x
def coldcheck(b,q,u,probe):
    cold.settlement(u)
    assert cold.physical_replay(probe,q,u)==b['frame']
    if u['arm']!='P':
        j=0
        while j<len(u['rows']):
            s=u['rows'][j]['s'];a=s['prices'][s['win']][0]
            assert a==u['tape'][j:j+len(a)]and all(not v['s']for v in u['rows'][j+1:j+len(a)])
            j+=len(a)
def batch(test):
    freeze=locked()
    jobs=panel('pilot')[:1]if test else fights()
    assert test or len(jobs)==24
    assert pv.ac.OUT==pv.h.OUT==OUT
    with ExitStack()as stack:
        v=stack.enter_context(closing(pv.Verify()))
        h={tag:stack.enter_context(closing(Host(tag)))for tag in ['next','a4']}
        if not test:
            b,q=game(panel('pilot')[0],v)
            for a in FULL:assert 'gap' not in run(h,v,b,q,a)
        for i,r in enumerate(jobs):
            path=('practice'if test else 'full')+'/'+r['id']+'.gz'
            if (OUT/path).exists():
                assert get(path)['lock']==freeze;continue
            b,q=game(r,v)
            order=FULL[:];random.Random(325+i//2).shuffle(order)
            if i%2:order.reverse()
            out={}
            for a in order:
                try:
                    z=run(h,v,b,q,a)
                    if 'gap'not in z:
                        assert z['won']==(z['settled']>0)
                        if a=='archive':
                            assert z['tape']==get('base/'+r['id']+'.gz')['fight']['tape']
                        if test:coldcheck(b,q,orjson.loads(orjson.dumps(z)),v.probe)
                except Exception:
                    if test:raise
                    z={'gap':'exception','detail':traceback.format_exc()[-2000:]}
                out[a]=z
            save(path,orjson.dumps(dict(arms=out,order=order,lock=freeze,public=b['public'])))
            info(r['id'],[(a,u.get('gap',u.get('settled')))for a,u in out.items()])
def verify_cold():
    seal=locked();rows=[]
    with closing(pv.g.Probe('g3'))as probe:
        for r in fights():
            d=get('full/'+r['id']+'.gz');assert d['lock']==seal
            b=pv.from_p2(probe,'dev',(r['i'],r['j']));q=request(r)
            assert pv.hdr(b['prefix'])==q and b['public']==d['public']
            pt=d['arms']['P'].get('whole')
            for a in FULL:
                u=d['arms'][a];bad=u.get('gap','')
                if not bad:coldcheck(b,q,u,probe)
                rows.append(dict(id=r['id'],cell=r['cell'],donor=r['donor'],enc=b['prefix']['enc'],entry=b['prefix']['entry'],
                  arm=a,status=bad or 'FULL',order=d['order'].index(a),steps=len(u.get('tape',[])),won=int(u['won'])if not bad else '',
                  hp=u.get('settled',''),paid=u.get('paid',''),drink=u.get('drink',''),discard=u.get('discard',''),
                  ns=u.get('whole',''),cpu=u.get('cpu',''),ratio=u['whole']/pt if pt and not bad else '',
                  restore=u.get('restore_ns',''),combat=u.get('wall','')))
    export('FULL.csv',rows)
    info('cold',len(rows),Counter(z['status']for z in rows))
if __name__=='__main__':
    if sys.argv[1]=='cold':verify_cold()
    else:batch(sys.argv[1]=='test')
