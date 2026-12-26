"""Post-review safety adapter for future research. Never used to change locked denominators."""
from wide1 import screen,Game,send,walk
from real1 import Auto
def inspect_opening(f):
    result=screen(f,True)
    cards={x['kind']for x in f['deck']}
    if {'RageCard','NeowsFury'}<=cards:
        result.update(admit=0,agent='none',missing=sorted(set(result['missing'])|{'timing.pending-rage'}))
    return result
def study(lab,request):
    # lab must already bind and authorize the actual request. No bypass to b2.
    from compare5 import history
    v=inspect_opening(history(lab(**request)[0],request))
    if not v['admit']:return dict(eligibility=v)
    machine=Auto()
    try:return dict(eligibility=v,course=walk(lab,machine,request,send,Game))
    finally:machine.close()
