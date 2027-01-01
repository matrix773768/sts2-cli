"""Recheck consequential disagreements using another draw horizon and another way
to spend resources. Weight final settlement, without subtracting any paid cost twice."""
from decision7 import Confirm
from balance7 import Pack
from passage7 import choose
def params(name):
    a=name.split('_')
    assert a[0]=='G'
    _,schedule,rule,gate,margin,seed=a
    assert schedule in ('full','gap','uniform','blind')and rule in ('mix','late','equal','more','same','deep','dual')
    return dict(design='complement',compact=True,limit=384,restore=2,order='cash',
        extra='control',boost=2,policy=0,roll=6,weight=.6,key=613473110+int(seed)*18000009281,
        query='G',units=1,focus=schedule,gate=int(gate),blend=rule,threshold=int(margin)*.1)
def dispatch(q,cfg,plan,lane):
    assert cfg['design']=='complement'
    return More(q,cfg,plan,lane)
def cost(n):return max(1,min(180,round(n)))
class More(Pack,Confirm):
    def plan(self):
        cfg=self.cfg
        rate=len(self.population)/len(self.focus)
        # A fixed sample target per eligible offer. Redistribution does not depend
        # on results of any new samples. Full and uniform share the same gate.
        rule=cfg['blend']
        if rule=='more':return [(0,0,cost(17*rate))]
        if rule=='deep':return [(3,0,cost(8*rate))]
        if rule=='dual':return [(0,14,cost(12*rate))]
        style=0 if rule=='same'else 14
        return [(0,style,cost(6*rate)),(3,0,cost(4*rate))]
    def confirm(self):
        old=self.provisional
        scores=[None]*len(self.words)
        rule=self.cfg['blend']
        for j,k in enumerate(self.focus):
            c=self.net[k];r=self.rollout[k]
            vals=[block['values'][j]for block in self.steps[2:]]
            if None in vals:continue
            y=vals[0]
            if rule=='more':
                n=len(self.steps[2]['job']['keys'])
                score=.4*c+.6*(6*r+n*y)/(6+n)
            elif rule=='deep':score=.2*c+.4*r+.4*y
            elif rule=='dual':score=.4*c+.3*(r+y)
            elif rule=='equal':score=(c+r+y+vals[1])*.25
            elif rule=='late':score=(r+y)*.25+.5*vals[1]
            else:score=.15*c+.25*r+.3*y+.3*vals[1]
            scores[k]=score
        if scores[old]is None or scores[0]is None:return self.final(old,self.pooled,'unexamined')
        best=choose(scores,self.cfg['threshold'])
        if best and best!=old and scores[best]<scores[old]+.35:best=old
        return self.final(best,scores,'contest')
