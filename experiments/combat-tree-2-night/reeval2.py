"""Diagnostic host for ticket repricing and P(any crossing); not a policy variant."""
from build1 import replace as patch
def apply(v,local):
    k='pub(super) fn execute(){'
    v=patch(v,k,local('reeval')+'\n'+local('crossings')+'\n'+k)
    k='            "por"=>por_bench'
    v=patch(v,k,'            "reeval"=>reeval(&g,initial,&net,&mut x),\n'+k)
    k='struct Trace2 {'
    v=patch(v,k,k+'\n    once:[f64;5],')
    k='        join!(via,turn,event,rule,policy,cross,heavy,shuffle,phase);'
    v=patch(v,k,k+'\n        for i in 0..5{self.once[i]+=(other.once[i]-self.once[i])*w;}')
    for idx,field in enumerate(['turn','cross','heavy','shuffle','phase']):
        k='self.'+field+'+=1.'
        v=patch(v,k,k+f';self.once[{idx}]=1.')
    k='for k in 0..r.acts.len(){self.masses(k)}'
    return patch(v,k,k+'\n        if self.cfg.flags&128!=0{for k in 0..r.acts.len(){self.report_passage(k)}}')
