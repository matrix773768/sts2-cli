"""Extend only the missing technical-status serialization. The locked terminal reader is unchanged."""
from lab15 import *
from rp_roots15 import prepare,libpath,SOURCE
import rp_lineage15 as lineage

UNRESOLVED='Unresolved("CrystalSphereDigMenu")'
def validate(item):
    x=fast(open_pin(item['file']))
    assert x['verified'] and x['world']['status']==x['status']==item['status']==UNRESOLVED
    assert x['seed']==item['seed'] and x['identity']==read(PLAN)['identity'] and not x['result']['invalid']
    return max(r['ov_pre']['act'] for r in x['world']['rows'])
def resume():
    gate()
    assert not (JOB/'samples/confirm').exists()
    assert sha(HOME/'rp_roots15.py')==read(RULE)['scripts']['rp_roots15.py']
    slots=read(PLAN)['slots'];exceptions=[]
    for item in fast(SOURCE/'F'/'manifest.json.gz')['items']:
        if item['status']!=UNRESOLVED:continue
        s=item['seed'];slot=slots[str(s)]
        assert slot['role']=='F' and item['split']==sha(PLAN)
        meta=dict(seed=s,pos=slot['pos'],role='F',assigned=slot['act'],status='technical',terminal=UNRESOLVED,
                  reason='nonterminal source outside RP12 rec',reached=validate(item),seconds=0.)
        result=dict(db=[],meta=meta,slot=sig(slot))
        dest=libpath('F',s)
        if not dest.exists():put5(dest,result)
        assert fast(dest)==result
        exceptions.append(dict(seed=s,source=item['file']['sha256'],disposition=sha(dest),status=UNRESOLVED))
    assert len(exceptions)==2
    emit('technical.json',dict(affected=exceptions,reader=sha(HOME/'rp_resume15.py'),locked=sha(RULE)))
    prepare('F')
def check_f():
    original=lineage.verify_window
    def verify(x,item,slot):
        if item['status']!=UNRESOLVED:return original(x,item,slot)
        q=x['meta']
        assert q['seed']==item['seed']==slot['seed'] and q['status']=='technical' and not x['db']
        assert q['assigned']==slot['act']==1+slot['pos']%2 and slot['pos']==q['pos']
        assert q['terminal']==UNRESOLVED and validate(item)==q['reached']
        assert x['slot']==sig(slot) and item['split']==sha(PLAN)
        return 0
    assert read(RES/'technical.json')['reader']==sha(HOME/'rp_resume15.py')
    lineage.verify_window=verify
    lineage.run('F')
if __name__=='__main__':resume() if sys.argv[1]=='resume' else check_f()
