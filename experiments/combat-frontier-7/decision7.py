"""Reopen only a contest between legal finalists. Full and uniform use exactly the same menu."""
from passage7 import Watch,choose,baseprice,agenda
from adaptive7 import rank
import math
def params(name):
    a=name.split('_')
    if a[0]=='J':
        _,strategy,method,dose,gate,seed=a
        assert strategy in ('gap','full','uniform','blind','weak','loose','mixed','near','fade')
        assert method in ('DH','DR','DN','RH','RN','RR','DD','DX','DL','B1')
        return dict(design='joint',key=613473110+int(seed)*18000009281,restore=2,order='cash',policy=0,boost=2,roll=6,
            focus=strategy,query=method,units=int(dose),gate=int(gate),weight=.6)
    from fusion7 import params
    return params(name)
def dispatch(q,cfg,plan,lane):
    if cfg['design']=='joint':return Confirm(q,cfg,plan,lane)
    from fusion7 import dispatch
    return dispatch(q,cfg,plan,lane)
class Confirm(Watch):
    def prepare(self,x):
        self.rollout=[None]*len(self.words);records=[None]*len(self.words)
        for i,v,col in zip(x['job']['indices'],x['values'],x['evidence'],strict=True):
            self.rollout[i]=v;records[i]=col
        self.pooled=baseprice(self.net,self.rollout)
        if self.pooled[0]is None or len(agenda(self.pooled))<2:return False
        self.provisional=rank(self.pooled,self.cfg['margin'])[1]
        self.focus=self.select(self.pooled,records)
        self.population=agenda(self.pooled)
        return True
    def worthwhile(self):
        cfg=self.cfg
        gate=cfg['gate'];a=self.provisional
        if not gate:return True
        if a!=0 or self.firstpick!=a:return True
        # Change the depth on sensitivity to supply, current-payment risk and
        # paired uncertainty. Screens do not depend on any true future state.
        table=self.rates
        maxgain=max(row[4]for row in table.values())
        uncertainty=max(max(v[3],abs(v[1]-v[2]))for v in table.values())
        if gate==3:return False
        if gate==2:return any(row[3]>.5 and row[4]>1. or row[1]>1 for row in table.values())
        if max(self.rollout[i]for i in self.population)<=0:
            return max(self.net[i]for i in self.population)>=0
        return maxgain>.55 and uncertainty>.25
    def final(self,pick,scores,reason):
        return self.end(pick,values=scores,initial=self.firstpick,base=self.provisional,
            prior=self.pooled,priority={str(i):v for i,v in self.rates.items()},
            windows={str(i):v for i,v in self.hints.items()},focus=self.focus,reason=reason)
    def plan(self):
        cfg=self.cfg;job=cfg['query']
        slots=len(self.focus)
        # At a fixed root the total expected number of paired worlds is held
        # roughly constant. Escalation control is a new comparison, not extra credit.
        k=cfg['units']*len(self.population)/slots
        program=[]
        if job[0]=='D' or job=='B1':
            depth=3 if job=='DL'else (1 if job=='B1'else 2)
            policy=14 if job=='DX'else 0
            program.append((depth,policy,max(1,round(k))))
        if job not in ('DD','DL','DX'):
            second=job[1]
            u=14 if second=='H'else 100 if second=='N'else 0
            n=2*k if job[0]in ('D','B')else 4*k
            if u==100:n*=.4
            program.append((0,u,min(192,max(1,round(n)))))
        return program
    def proceed(self,x):
        if len(self.steps)==1:return super().proceed(x)
        if len(self.steps)==2:
            if not self.prepare(x):
                return self.end(self.firstpick,values=self.net,initial=self.firstpick,reason='limit')
            if not self.cfg['units']or not self.worthwhile():
                return self.final(self.provisional,self.pooled,'hold')
            self.program=self.plan()
        pos=len(self.steps)-2
        if pos<len(self.program):
            d,policy,n=self.program[pos]
            return self.more(self.focus,n,d,3+pos,policy,224,1)
        return self.confirm()
    def confirm(self):
        scores=[None]*len(self.words)
        cfg=self.cfg;original=self.provisional;method=cfg['query']
        for j,i in enumerate(self.focus):
            new=[x['values'][j]for x in self.steps[2:]]
            if None in new:continue
            c=self.net[i];r=self.rollout[i]
            if len(new)==2:
                v=.18*c+.22*r+.32*new[0]+.28*new[1]
            elif method[0]=='D':
                v=.2*c+.35*r+.45*new[0]
            elif method=='RR':
                n=self.program[-1][-1]
                v=.4*c+.6*(r*cfg['roll']+new[0]*n)/(n+cfg['roll'])
            else:v=.4*c+.2*r+.4*new[0]
            scores[i]=v
        if cfg['focus']=='blind'and original not in self.focus:
            return self.final(original,self.pooled,'outside')
        if scores[original]is None or scores[0]is None:
            return self.final(original,self.pooled,'incomplete')
        pick=choose(scores,cfg['margin'])
        # An alternative other than the anchor or the current winner also needs
        # a material improvement over the prior winner, now on identical evidence.
        if pick and pick!=original and scores[pick]<scores[original]+.35:pick=original
        return self.final(pick,scores,'contest')
