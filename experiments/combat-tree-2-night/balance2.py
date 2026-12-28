"""Separate interventions on horizon value and lane scheduling."""
from build1 import replace as patch
def apply(v,local):
    k='    fn allocate(&mut self){'
    v=patch(v,k,local('balance')+'\n'+k)
    k='        self.z.open_cost=self.z.fuel;'
    v=patch(v,k,k+'''
        let pair=self.cfg.study&768;
        let anchor=if pair!=0{self.nodes[0].acts.iter().map(|a|a.v).collect::<Vec<_>>()}else{Vec::new()};
        let first=self.nodes[0].win;''')
    k='            let lane=&mut q[leader];'
    v=patch(v,k,'''            if pair!=0 && best>0.{leader=self.balance(&q,leader,&anchor,first,pair)}
'''+k)
    k='        let y=forecast(self.data.p.game,f,self.cfg.leaf);'
    v=patch(v,k,'''        let mut y=forecast(self.data.p.game,f,self.cfg.leaf);
        if self.cfg.study&1024!=0{y=(y-self.pending_damage(&f.m.state)).max(0)}''')
    return v
