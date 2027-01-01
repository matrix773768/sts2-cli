"""Production entry. Skip the approximate two-hand hint on interrupted deaths.
The native trajectory and the C network still observe the actual active phase.
No encounter, identifier or outcome classifier. The old G_ labels are diagnostics."""
import play7
from concord7 import More
from passage7 import agenda
import public7
old_dispatch=public7.dispatch
LIMIT=1_000_000  # sts2-core Creature::is_beaten_sentinel
class PhaseAware(More):
    def select(self,v,records):
        self.special=[]
        for i in agenda(v):
            column=self.first[i]
            if column['hp']is not None:continue
            for enemy in column['bound']['enemies']:
                if enemy['hp']>=LIMIT:self.special.append([i,enemy['hp']])
        if not self.special:return super().select(v,records)
        # The projected HP difference across these phases has no common scale.
        # Keep the entire second-stage estimator and pricing margin unchanged.
        saved=self.cfg
        try:
            self.cfg=dict(saved,focus='gap')
            return super().select(v,records)
        finally:self.cfg=saved
    def final(self,*args):
        answer=super().final(*args)
        if self.special:answer['done']['interrupted']=self.special
        return answer
def dispatch(q,cfg,plan,lane):
    if cfg.get('forecast_guard'):
        assert cfg['design']=='complement'and cfg['focus']=='full'
        return PhaseAware(q,cfg,plan,lane)
    return old_dispatch(q,cfg,plan,lane)
def version(name):
    v=play7.version(name)
    if name in ['Plan','Plan1','Plan2','Plan3','Plan4']:
        return dict(v,forecast_guard=True)
    return v
def launch(tag):
    assert public7.dispatch in (old_dispatch,dispatch)
    public7.dispatch=dispatch
    return play7.launch(tag)
