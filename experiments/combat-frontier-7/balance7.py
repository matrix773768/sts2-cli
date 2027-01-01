"""Cross the same current-turn budget, stock access and transport options
with the internal price policy. All modes have a raw wire equivalent."""
from adaptive7 import config
from horizon7 import Wave
from fusion7 import Blend
from decision7 import Confirm
from pathway7 import Decision
from mileage7 import extend
def params(name):
    prefix=name.split('_',3)
    if prefix[0]in ('Raw','Pack'):
        coding,size,access,base=prefix
        assert access in ('control','access','hand','rank','reserve')
        d=config(base);assert d['design']in CLASSES
        return dict(d,core=d['design'],design='encoded',limit=int(size),extra=access,compact=(coding=='Pack'))
    from public7 import params
    return params(name)
def dispatch(q,cfg,plan,lane):
    if cfg['design']=='encoded':return CLASSES[cfg['core']](q,cfg,plan,lane)
    from public7 import dispatch
    return dispatch(q,cfg,plan,lane)

def unpack(values,boards):
    visits=0
    for line in values:
        for r in line:
            if 'index7'in r:
                i=r.pop('index7')
                assert r.get('hp')is None and 0<=i<len(boards)and 'bound'not in r
                r['bound']=boards[i]
                visits+=1
            if 'recourse'in r:visits+=unpack(r['recourse']['inner'],boards)
    return visits
class Pack:
    def candidates(self):
        return extend(self.q,super().candidates(),self.cfg['extra'])
    def more(self,*args,**kwargs):
        order=super().more(*args,**kwargs)
        if self.cfg['compact']and self.job['depth']and not self.job['detail']:
            self.job['pack7']=True
        return order
    def update(self,msg):
        if self.job.get('pack7'):
            table=msg.pop('table7')
            n=unpack(msg['columns'],table)
            assert n>=len(table)
            decision=super().update(msg)
            self.steps[-1]['transport']=[n,len(table)]
            return decision
        else:assert 'table7'not in msg
        return super().update(msg)
class Screen(Pack,Wave):pass
class Cautious(Pack,Blend):pass
class Joint(Pack,Confirm):pass
class Handoff(Pack,Decision):pass
CLASSES=dict(wave=Screen,panel=Screen,paired=Cautious,joint=Joint,reopen=Handoff)
