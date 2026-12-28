"""A known successor at a suspended random hit may end this turn at once."""
from build1 import replace as patch
def apply(v,local):
    k='    fn bill(&mut self,f:Front)->f64{'
    v=patch(v,k,local('swordage')+'\n'+k)
    k='        let mut y=forecast(self.data.p.game,f,self.cfg.leaf,self.cfg.study);'
    return patch(v,k,'''        // Only the baseline estimate looks through the suspension.
        // Do not change the action, outcome list, paid component or bounds.
        let f=if self.cfg.study&8192!=0{self.forced_finish(f)}else{f};
'''+k)
