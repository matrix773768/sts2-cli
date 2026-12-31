impl PairActor {
    fn reprice_play(&mut self,s:Hand,c:Choice,mode:u8)->f64 {
        let mut value=0.;
        let later=consume(self.i,self.rules.a,s,c,|child,p|{
            // If still in the actual turn use the D21 action anticipated at the
            // observation. The forecast only. Public play re-decides there.
            let k=self.choose(child,2,true);
            value+=p*self.reprice_play(child,k,mode)
        });
        if let Some(g)=later{
            let hands=self.rules.deal(g.f,g.b);
            if mode==b'T'||(mode==b'J'&&hands.len()<=3){
                return c.paid as f64+self.pre(g,3)
            }
            if let Some(&x)=self.delayed.get(&g){return c.paid as f64+x}
            let mut estimate=0.;
            for &(h,b,p)in hands.iter(){
                let obs=g.open(self.i,h,b);
                estimate+=p*self.delayed_hand(obs)
            }
            self.delayed.insert(g,estimate);
            value+=c.paid as f64+estimate
        }
        value
    }
    fn delayed_hand(&mut self,s:Hand)->f64{
        let k=self.choose(s,2,false);
        let mut value=0.;
        if let Some(g)=consume(self.i,self.rules.a,s,k,|child,p|{
            value+=p*self.delayed_hand(child)
        }){
            value+=k.paid as f64+self.pre(g,2)
        }
        value
    }
    fn priced_step(&mut self,s:Hand,c:Choice,mode:u8)->Choice {
        Choice{quote:self.reprice_play(s,c,mode),..c}
    }
}
