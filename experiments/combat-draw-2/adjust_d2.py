"""Trust region for unobserved intervals only. Explicit atoms always back up 100%."""
from extend import *
def revised():
    v=more(inputs())
    x=v['math12.rs']
    x=once(x,'if self.flags_d&8!=0{self.focus_d();}',
       'if self.flags_d&8!=0 && (self.pool12.is_some()||self.flags_d&4096==0){self.focus_d();}')
    x=once(x,'sum+=p*(q.law.t.via+q.init)+atom*(self.value(q)-q.init);',
      '''sum+=p*(q.law.t.via+q.init)+self.delta_d(q);''')
    x=once(x,'diff+=self.weight_d(q)*(self.value(q)-q.init);','diff+=self.delta_d(q);')
    x=once(x,'fn weight_d(&self,q:&Credit)->f64{','''fn delta_d(&self,q:&Credit)->f64{
        let gap=q.law.p-self.real_d(&q.law);let delta=self.value(q)-q.init;
        let shrink=if self.flags_d&1024!=0{0.5*delta}
            else if self.flags_d&2048!=0{delta.clamp(-3000.,3000.)}
            else{0.};
        self.weight_d(q)*delta+gap*shrink
    }
    fn weight_d(&self,q:&Credit)->f64{''')
    # Only alter deterministic fuel, never stop at a time read from a clock.
    x=once(x,'fn install12(&mut self,s:State){','''fn install12(&mut self,s:State){
        if let Ok(a)=std::env::var("D2_FUEL"){
            let ratio=a.parse::<u64>().unwrap();assert!((25..=200).contains(&ratio));
            self.stop=self.stop*ratio/100;
        }''')
    v['math12.rs']=x
    return v
if __name__=='__main__':build(sys.argv[1],revised())
