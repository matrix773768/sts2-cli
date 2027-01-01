"""Typed alignment. A separate policy, horizon or population is never a residual."""
from dataclasses import dataclass,replace
@dataclass(frozen=True)
class Contract:
    state:str
    target:str
    start:str
    window:str
    stop:str
    objective:str
    units:str
    direction:str
    policy:str
    population:str
    constraints:tuple
    version:int=12
def align(pred,measured):
    if not isinstance(pred,Contract)or not isinstance(measured,Contract):raise ValueError('missing')
    if not all(vars(pred).values())or pred!=measured:raise ValueError('semantics')
    return True
class Book:
    def __init__(self):self.used={}
    def spend(self,key,source,site):
        if source in ('settlement','R','R14','D3')or key in self.used:raise ValueError('stream')
        self.used[key]=site
def failures():
    p=Contract('sample','slot0','C','one','pre-reveal','feasible','event','higher','bounded','uniform',(6,5,0))
    s=Contract('sample','player','C','two','C or T','payment','HP','lower','Plan','natural',('all',))
    checks={}
    for k,a,b in [
        ('f7_both_mismatch',p,replace(p,target='aggregate',objective='kill and hold',constraints=('all',))),
        ('pressure18_mismatch',s,replace(s,policy='F7',population='stress18')),
        ('sibling_state',p,replace(p,state='sibling')),('wrong_subject',p,replace(p,target='slot1')),
        ('wrong_horizon',p,replace(p,window='two')),('wrong_unit',p,replace(p,units='HP')),
        ('wrong_policy',p,replace(p,policy='Plan')),('stale_version',p,replace(p,version=11)),
        ('bad_constraint',p,replace(p,constraints=(9,5,0))),('missing',p,None)]:
        try:align(a,b)
        except ValueError as e:checks[k]=str(e)
        else:raise AssertionError(k)
        assert align(a,a)
    ledger=Book()
    ledger.spend(1,'sim','process+hp')
    for k,i,src in [('stream_reuse',2,'settlement'),('double_spend',1,'sim')]:
        try:ledger.spend(i,src,'again')
        except ValueError as e:checks[k]=str(e)
        else:raise AssertionError(k)
    return checks
