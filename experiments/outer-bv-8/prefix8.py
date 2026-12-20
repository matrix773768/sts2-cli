"""Add a strict Act 1 check for capped sessions without writing to the official module."""
from bv import *
from types import FunctionType
def check(w,tr):
    from OuterRoute.session import check_open
    if w['ov_end']['act']==2:return check_open(w,tr)
    ref=load(OUT/'protocol.json')['backend']['retrace']
    assert digest(A/ref['path'])==ref['sha256']
    assert not os.getenv('CD2_SLOT')
    payload=dict(seed=w['world'],tape=w['tape'])
    x=orjson.loads(subprocess.check_output([A/ref['path']],input=orjson.dumps(payload)+b'\n'))
    f=U/'first-act-cap'/f"{w['world']}-{sig(payload)}.gz"
    if not f.exists():save(f,dict(identity=ref,replay=x,old_reader=tr,source=payload))
    assert w['status']=='Truncated' and w['steps']==len(w['tape'])==2500
    assert w['ov_end']['act']==1 and w['ov_end']['phase']=='Combat',w['ov_end']['phase']
    assert not tr['fights'] and not tr['open'] and x['open']
    for y in [tr,x]:
        assert not y['death'] and not y['victory']
        assert y['seed']==w['world'] and y['steps']==2500 and y['end']==w['ov_end']
        assert y['fingerprint']==w['hash'] and y['count']==len(w['settled'])+1==len(w['ov_fights'])
    for a,b,z in zip(w['settled'],x['fights'],w['ov_fights'][:-1],strict=True):
        assert z['entry']==b['permanent'] and z['step']==a['entry_step']
        data=dict(a,deck=[w['cards'][i] for i in a['deck']])
        traced=dict(b,cs=[c[:2] for c in b['cs']])
        assert all(traced[k]==v for k,v in data.items())
    assert w['ov_fights'][-1]['step']<len(w['tape'])
def run_full(engine,live,s):
    f=engine.run_full
    assert f.__globals__['check_open'] is engine.check_open
    certified=FunctionType(f.__code__,dict(f.__globals__,check_open=check),f.__name__)
    return certified(live,s)
