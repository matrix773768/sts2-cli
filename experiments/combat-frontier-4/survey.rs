// One Ledger per battle. Stores conditional effects, not a line of chosen play.
// No persistent writes from a speculative decision branch.
use std::collections::{BTreeSet,HashMap};
use std::cell::Cell;
#[derive(Clone,Default)]
struct Entry{
    origin:usize,early:bool,delta:[i32;4],stamp:u32,slot:usize,
    uses:Cell<usize>,
}
#[derive(Clone,Default)]
pub struct Ledger{
    store:HashMap<CardFact,Entry>,early_spent:usize,bank_spent:usize,epoch:usize,
    epoch_stuff:Vec<(String,i32)>,seq:u32, journal:Vec<Value>, removed:Vec<Value>,
    pub pre:u64,pub update:u64,pub survey:u64,pub before:usize,pub edges:usize,
    pub invalid:Cell<usize>,pub quotes:Cell<usize>,pub third:Cell<usize>,
    pub returns:Cell<usize>,pub witnesses:Cell<usize>,pub changed:Cell<usize>,
}
fn stable(b:&Board)->Vec<(String,i32)>{
    b.powers.iter().filter(|(k,_)|!matches!(k.as_str(),"Strength"|"Dexterity"|"Vulnerable"|"Weak"|"Frail")).cloned().collect()
}
fn declared(b:&Board,c:&CardFact)->bool{
    b.hand.iter().chain(&b.discard).chain(&b.top).chain(&b.bottom).chain(&b.play).any(|u|u==c)||b.bag.iter().any(|(u,n)|u==c&&*n>0)
}
impl Ledger{
    fn observe_delta(&self,old:&Board,new:&Board,c:&CardFact,target:Option<usize>)->Option<[i32;4]>{
        if c.cost<0 || c.cost!=c.base_cost as i32 || old.turn!=new.turn || new.choice.is_some()
           || old.enemies.len()!=new.enemies.len() || c.replay!=0 || old.energy-new.energy!=c.cost {return None}
        let base=unit(c,true);
        let mut delta=[0;4];
        let mut useful=false;
        if let Some(i)=target{
            let e=old.enemies.get(i)?;let u=new.enemies.get(i)?;
            if e.kind!=u.kind||u.hp<=0||e.hp<=0||base.all{return None}
            let raw=e.hp-u.hp+e.block-u.block;
            let mut predicted=(base.hit+base.swings*power(&old.powers,"Strength")).max(0);
            if power(&old.powers,"Weak")>0{predicted=predicted*3/4}
            let vulnerable=power(&e.powers,"Vulnerable")>0;
            if vulnerable{predicted=predicted*3/2}
            if base.hit>0 && raw>0 && raw<100 && !matches!(c.kind.as_str(),"BodySlam"|"Bully"|"Whirlwind"|"FiendFire"|"Rampage"|"HeavyBlade"){
                let correction=(raw-predicted)as f64/if vulnerable{1.5}else{1.}/if power(&old.powers,"Weak")>0{0.75}else{1.};
                delta[0]=(correction.round() as i32).clamp(-base.hit,26);useful=true;
            }
            let vuln=power(&u.powers,"Vulnerable")-power(&e.powers,"Vulnerable");
            if vuln>0{delta[3]=vuln-base.vuln;useful=true;}
        }
        if base.guard>0 && new.block>=old.block && power(&old.powers,"Frail")==0{
            delta[1]=(new.block-old.block-power(&old.powers,"Dexterity")-base.guard).clamp(-base.guard,15);
            useful=true;
        }
        let strength=power(&new.powers,"Strength")-power(&old.powers,"Strength");
        if (1..=6).contains(&strength){delta[2]=strength-base.setup;useful=true}
        if useful{Some(delta)}else{None}
    }
    fn explore(&mut self,d:&Driver,quota:usize,early:bool,cfg:Config)->usize{
        let mut spent=0;let mut epoch=0;
        while spent<quota{
            // Each episode is a legal public-conditioned world. Its anchor is
            // never copied back to real combat. Test competing payments as siblings.
            let key=mix(cfg.salt^0xa4b599280001^((self.epoch as u64)<<24)^((early as u64)<<48)^epoch);
            let(mut sim,mut f)=fresh(d,key);let mut prefix=Vec::new();
            epoch+=1;let mut series=0;
            for depth in 0..6{
                let v=f.view();let b=v.combat.unwrap();
                let options=index(&f);
                if options.is_empty()||spent>=quota{break}
                let mut seen=BTreeSet::new();
                let mut branches=Vec::new();
                let mut end=None;
                for &a in &options{
                    match v.menu[a]{
                        PlayCard{hand_idx,target}=>{
                            let c=&b.hand[hand_idx];
                            if !seen.insert(c)||self.store.contains_key(c){continue}
                            let priority=if c.kind=="Bash"||c.kind=="PerfectedStrike"||c.kind=="FightMe"||c.card_type=="Power"{0}else if c.damage>0||c.block>0{1}else{2};
                            branches.push((priority,a,hand_idx,target.map(|x|x as usize)));
                        }
                        EndTurn=>end=Some(a),
                        _=>{}
                    }
                }
                branches.sort_unstable();
                let mut example=None;
                for (_,a,i,target)in branches{
                    if spent>=quota{break}
                    let c=&b.hand[i];
                    let(mut clone,g)=fresh(&sim,mix(key^((depth+1)<<17)));
                    assert_eq!(g.view().combat,Some(b));assert_eq!(g.view().menu,v.menu);
                    let after=advance(&mut clone,&g,a);spent+=1;series+=1;
                    let Some(out)=after.view().combat else{continue};
                    if out.hp<=0 || clone.environment().outcome().is_some(){continue}
                    let change=self.observe_delta(b,out,c,target);
                    let valid=change.is_some() && stable(b)==self.epoch_stuff;
                    self.seq+=1;
                    if valid{
                        self.store.insert(c.clone(),Entry{origin:self.epoch,early,stamp:self.seq,slot:i,delta:change.unwrap(),..Default::default()});
                    }
                    self.journal.push(json!({"id":self.seq,"pre":early,"key":key,"prefix":prefix,"a":a,"tier":depth,"slot":i,
                        "name":c.kind,"level":c.level,"target":target,"energy":b.energy,"cost":c.cost,"delta":change,"accepted":valid,
                        "hit":target.and_then(|j|Some(b.enemies.get(j)?.hp-out.enemies.get(j)?.hp)),
                        "guard":out.block-b.block,"paid":b.hp-out.hp,"strength":power(&b.powers,"Strength"),"turn":b.turn}));
                    if example.is_none() && out.turn==b.turn && out.energy>0 && !early && epoch%2==1{example=Some(a)}
                }
                if spent>=quota{break}
                let a=if b.choice.is_some(){options[0]}else if let Some(e)=example{e}
                    else if let Some(e)=end{e}else{options[0]};
                let next=advance(&mut sim,&f,a);spent+=1;series+=1;
                prefix.push(a);
                if next.view().combat.is_none()||sim.environment().outcome().is_some()||next.view().combat.unwrap().hp<=0{break}
                f=next;
            }
            if series==0||epoch>=32{break}
        }
        spent
    }
    pub fn open(&mut self,d:&Driver,b:&Board,cfg:Config){
        let now=Instant::now();
        self.journal.clear();self.removed.clear();self.pre=0;self.before=0;self.survey=0;self.edges=0;
        for w in [&self.invalid,&self.quotes,&self.third,&self.returns,&self.witnesses,&self.changed]{w.set(0)}
        if cfg.research==2{self.store.clear()}
        let new=stable(b);
        let shift=self.epoch_stuff!=new;
        self.store.retain(|c,k|{
            k.uses.set(0);
            if shift||!declared(b,c){
                self.removed.push(json!([k.stamp,&c.kind,if shift{"effect"}else{"departed_or_repriced"}]));
                return false
            }
            true
        });
        self.removed.sort_by_key(|v|v[0].as_u64());
        self.epoch_stuff=new;
        self.update=now.elapsed().as_nanos()as u64;
        if cfg.research<2{return}
        if self.epoch==0 && cfg.research==4{
            let t=Instant::now();
            self.before=self.explore(d,cfg.advance,true,cfg);
            self.early_spent=self.before;
            self.pre=t.elapsed().as_nanos()as u64;
        }
        let t=Instant::now();
        let gap=b.hand.iter().chain(&b.top).chain(b.bag.iter().map(|(c,_)|c))
            .any(|c|!self.store.contains_key(c)&&(c.damage>0||c.block>0||c.card_type=="Power"));
        if gap && b.choice.is_none(){
            let credit=cfg.advance.saturating_sub(self.early_spent+self.bank_spent).min(cfg.bonus);
            self.edges=self.explore(d,cfg.live+credit,false,cfg);
            self.bank_spent+=self.edges.saturating_sub(cfg.live);
        }
        self.survey=t.elapsed().as_nanos()as u64;
    }
    pub fn report(&mut self)->Value{
        let mut used=vec![];
        for(c,v)in &self.store{
            if v.uses.get()>0{used.push((v.stamp,&c.kind,v.origin,v.early,v.slot,v.delta,v.uses.get()))}
        }
        used.sort_unstable();
        let r=json!({"decision":self.epoch,"renew":self.removed,"trials":self.journal,"used":used,"pre_edges":self.before,
          "online_edges":self.edges,"saved_bank":self.early_spent+self.bank_spent,"learned":self.store.len(),"refused":self.invalid.get(),
          "evaluated":self.quotes.get(),"third":self.third.get(),"fresh":self.returns.get(),"applications":self.witnesses.get(),"different":self.changed.get(),
          "ns":[self.pre,self.update,self.survey]});
        self.epoch+=1;r
    }
    fn price(&self,c:&CardFact,b:&Board,live:bool)->Unit{
        let mut r=unit(c,live);
        if let Some(y)=self.store.get(c){
            if !self.epoch_stuff.iter().all(|(k,n)|power(&b.powers,k)==*n)
                || b.powers.iter().any(|(k,n)|!matches!(k.as_str(),"Strength"|"Dexterity"|"Vulnerable"|"Weak"|"Frail")&& power(&self.epoch_stuff,k)!=*n){
                self.invalid.set(self.invalid.get()+1);return r
            }
            r.hit+=y.delta[0];r.guard+=y.delta[1];r.setup+=y.delta[2];r.vuln+=y.delta[3];
            r.source=y.stamp;r.early=y.early;r.age=self.epoch-y.origin;r.diff=y.delta!=[0;4];
        }
        r
    }
    fn count(&self,unit:&Unit){
        if unit.source==0{return}
        self.witnesses.set(self.witnesses.get()+1);
        if unit.age>0{self.returns.set(self.returns.get()+1)}
        if unit.diff{self.changed.set(self.changed.get()+1)}
        // Read back use counts by compact witness id. Does not change any price.
        if let Some(x)=self.store.values().find(|x|x.stamp==unit.source){x.uses.set(x.uses.get()+1)}
    }
}
