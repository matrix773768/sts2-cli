// PERF diagnostic only. Compare on cloned, blinded Driver states. No return to policy.
impl Environment {
    pub fn perf_equal(&self,b:&Self)->bool {
        self.opening==b.opening && self.rm.phase()==b.rm.phase() &&
        self.rm.combat==b.rm.combat && self.rm.run_state==b.rm.run_state
    }
    pub fn perf_strict(&self,b:&Self)->bool {
        self.perf_equal(b) && self.history==b.history && self.revision==b.revision &&
        format!("{:?}",self.rm)==format!("{:?}",b.rm)
    }
    pub fn perf_relaxed(&self,b:&Self)->bool {
        let (Some(l),Some(r))=(self.rm.combat.as_ref(),b.rm.combat.as_ref())else{return false};
        if l.player.discard==r.player.discard || l.player.discard.len()!=r.player.discard.len() ||
           l.player.hand!=r.player.hand || l.player.draw!=r.player.draw {return false}
        let mut a=l.player.discard.clone();let mut z=r.player.discard.clone();
        a.sort_by_key(|x|format!("{:?}",x)); z.sort_by_key(|x|format!("{:?}",x));
        if a!=z{return false}
        let mut c=l.clone();c.player.discard=r.player.discard.clone();
        c==*r && self.opening==b.opening && self.rm.phase()==b.rm.phase() && self.rm.run_state==b.rm.run_state
    }
    pub fn perf_action(&self,i:usize)->String {format!("{:?}", self.rm.combat.as_ref().unwrap().player.hand[i])}
    pub fn perf_rng(&self,b:&Self)->bool {
        self.rm.combat.as_ref().unwrap().run_rng==b.rm.combat.as_ref().unwrap().run_rng
    }
}
