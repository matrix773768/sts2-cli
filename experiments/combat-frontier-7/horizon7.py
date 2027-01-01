"""Development ablations of candidate access and the publicly conditioned continuation."""
from tactical7 import Early,Reuse
from adaptive7 import rank
import math

def params(name):
    if name.startswith('Wave'):
        # Suffix is a fixed public continuation profile, plus menu expansion / abstention.
        f,m,a,n=name[4:].split('_')
        return dict(design='wave',policy=int(f),boost=int(m),abstain=int(a),roll=int(n),
            restore=2,order='cash',weight=.6,confirm=0,depth=0,all=True)
    from passage7 import params
    return params(name)

def dispatch(q,cfg,plan,lane):
    if cfg['design']=='wave':return Wave(q,cfg,plan,lane)
    from passage7 import dispatch
    return dispatch(q,cfg,plan,lane)

def plus(q,offer,profile):
    if not profile:return offer
    def add(i,label):
        if len(offer['words'])==16 or [i]in offer['words']:return False
        act=q['actions'][i]
        if act['action'].startswith('DiscardPotion')or act['kind']=='end_turn':return False
        offer['words'].append([i])
        offer['kinds'].append(label)
        offer['witness'].append(act)
        return True
    ranked=q['ranked'];b=q['board']
    def setup(i):
        a=q['actions'][i]
        return (a['kind']=='card'and any(t['kind']==a['card']and (
            t['card_type']=='Power'or t['kind']=='FranticEscape')for t in b['hand']))
    if profile>=2:
        count=0
        for i in ranked:
            if setup(i):
                count+=int(add(i,'setup'))
                if count==2:break
    if not q['routes']or profile>=3:
        limit=4 if not q['routes']else 2
        seen={w[0]for w in offer['words']}
        count=0
        for i in ranked[:6]:
            if i in seen and profile<4:continue
            count+=int(add(i,'front'))
            if count==limit:break
    return offer

class Wave(Early):
    def candidates(self):
        return plus(self.q,super().candidates(),self.cfg['boost'])
    def more(self,indices,n,depth=1,domain=0,policy=0,cap=64,enum=3):
        p=self.cfg['policy'] if depth==0 else policy
        return super().more(indices,n,depth,domain,p,cap,enum)
    def proceed(self,x):
        if len(self.steps)==2 and self.cfg['abstain']:
            none=all(h==0 for h in x['values'])
            if none:
                arm=self.cfg['abstain']
                pick=0 if arm==1 else self.initial
                return self.end(pick,values=self.shallow,initial=self.initial,reason='flat')
        return super().proceed(x)
