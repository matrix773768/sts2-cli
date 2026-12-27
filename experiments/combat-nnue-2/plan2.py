"""Commit all selection and price budgets before any M/L/R run."""
from series2 import *
def choose():
    return min(('simple','enhancedNet'),key=lambda k:read(OUT/k/'C.json')['key'])
def nested():
    assert pin(DOC/'DESIGN.md')==get('schedule.json')['design']
    chosen=choose()
    fmt='extra' if chosen=='enhancedNet' else 'base'
    print('validation only',chosen,fmt,flush=True)
    from data2 import pack
    pack('real','quarter',25,fmt)
def commit():
    s=get('schedule.json')
    assert s['design']==pin(DOC/'DESIGN.md') and s['dev']==pin(OUT/'dev.gz')
    chosen=choose()
    other='simple' if chosen=='enhancedNet' else 'enhancedNet'
    stage=get('dev.gz')['groups']
    def rank(k,n,w):
        return [r['rank'] for room,m in zip(['Normal','Weak'],[n,w])
                for r in [x for x in stage[k] if x['room']==room][:m]]
    def make(k,arms,n,*v):
        f=lock(k,'r2',chosen,arms.split(),n,*v)
        if 'other' in f['weights']:
            f['weights']['other']=other
            f['models'][other]=pin(model(other))
        return f
    p={k:make(k,'mu once G T old small other',8) for k in ('M','L','R')}
    sub=rank('L',22,4)
    assert len(sub)==26
    p.update(noise=make('M','Th',8,rank('M',4,2)),screen=make('L','E2 G4 T4 T1 wide',2,sub),
       native=[stage['S'][0]['rank'],*sub],created=time.time(),design=s['design'],schedule=pin(OUT/'schedule.json'),
       segmentation='10000 donor replicates. L primary. Qmu near <= 0.25. Independent streams 2x72. All 8 G paths audited.',
       fallback='Log any internal cut. Reject the entire quotation and play the anchor. No replacements.',
       files={f.name:pin(f) for f in HOME.glob('*.py')})
    for a in ['simple','enhancedNet','small']:
        h=read(OUT/a/'model.json')
        assert pin(model(a))==h['sha'] and h['steps']==3000
    assert read(OUT/choose()/'model.json')['features']==read(OUT/'small/model.json')['features']
    print('locked',chosen,save('plan.json',p))
if __name__=='__main__':(nested if sys.argv[1]=='nested' else commit)()
