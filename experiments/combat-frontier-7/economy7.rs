// Public hand heuristics used solely for continuations, never as simulated outcomes.
// Policy bits 2 deadline, 4 conversion/setup, 8 aggressive, 16 protective, 32 potion.
#[derive(Clone,Copy,Default)]
pub(crate) struct Budget7 {
    flags:usize,price:i32,pub countdown:i32,pub escape:i32,pub prob:i32,pub damage:i32,
    pub capacity:i32,pub budget:i32,pub scarce:i32
}
impl Budget7 {
    pub(crate) fn new(b:&Board,flags:usize)->Self{
        let mut z=Budget7{flags,price:6,..Default::default()};
        let mut enemy=0;
        for e in &b.enemies{
            if e.hp<=0{continue}
            enemy+=e.hp+e.block;
            z.countdown=z.countdown.max(stacks(&e.powers,"Sandpit"));
        }
        z.damage=enemy;
        if flags&8>0{z.price=9}
        if flags&16>0{z.price=4}
        if flags&2==0 || z.countdown==0{return z}
        let max=b.max_energy.clamp(0,8) as usize;
        let mut count=0;let mut attack=0;let mut slots=0;
        let dex=stacks(&b.powers,"Strength");
        let mut account=|t:&CardFact,n:i32|{
            if t.card_type=="Attack" && t.cost<=max as i32 {
                attack+=n*(t.damage+dex).max(0);
                slots+=n*t.cost.max(1);
            }
            count+=n;
        };
        for c in b.hand.iter().chain(&b.discard).chain(&b.top).chain(&b.bottom){account(c,1);}
        for (c,n)in &b.bag{account(c,*n as i32);}
        let speed=(attack*max as i32/slots.max(1)).min(attack*6/count.max(1)).clamp(10,100);
        let needed=enemy.saturating_sub(speed/2)/speed.max(1);
        z.capacity=speed;
        z.budget=needed;
        let turn=(z.countdown-1).max(0);
        let n=(5*turn)as usize;
        let can=|t:&CardFact|t.kind=="FranticEscape"&&t.cost>=0&&t.cost<=max as i32;
        let unknown:usize=b.bag.iter().map(|u|u.1).sum();
        let good:usize=b.bag.iter().filter(|u|can(&u.0)).map(|u|u.1).sum();
        let draws=n.saturating_sub(b.top.len()).min(unknown);
        let mut miss=1.;
        if b.top.iter().any(can)&&b.top.len()<=n{miss=0.;}
        if b.bottom.iter().any(can)&&b.top.len()+unknown+b.bottom.len()<=n{miss=0.;}
        // Probability on the current unknown multiset only. Never use hidden sequence.
        for k in 0..draws{
            miss*=((unknown-good).saturating_sub(k)as f64)/((unknown-k)as f64);
        }
        z.prob=(miss*100.+0.5)as i32;
        z.scarce=needed+1-z.countdown;
        if z.countdown==1{
            z.escape=2800
        }else if enemy<=speed{z.escape=0}
        else{
            z.escape=if z.scarce>=0{48}else{12};
            z.escape+=z.prob*(if z.scarce>=0{68}else{22})/100;
            if z.countdown==2 && z.scarce>=0{z.escape+=24;}
        }
        z.price=z.price.max(if z.scarce>=0{9}else{7});
        z
    }
    fn item(&self,c:&CardFact,x:&mut Item,b:&Board){
        let name=c.kind.as_str();
        if self.flags&2>0 && self.countdown>0 && name=="FranticEscape"{
            x.bonus+=self.escape;
            // Delay paying until attacks securing a kill are considered. A new
            // available hand is always re-priced by the policy.
            x.priority-=14;
        }
        if self.flags&4==0{return}
        let more=self.damage>65;
        let early=self.damage>115;
        let attacks=b.hand.iter().filter(|t|t.card_type=="Attack").count()as i32;
        match name{
            "HellraiserCard"|"CrueltyCard"|"DemonForm"|"Inflame"|"Corruption"|"StampedeCard"|
            "Rupture"|"FeelNoPain"|"Juggernaut"|"DarkEmbrace"|"Brutality" if more=>{
                x.bonus+=if early{92}else{41};x.priority+=56;
            }
            "Bash"|"Thunderclap"|"Shockwave"|"Uppercut"|"Taunt"|"Tremble" if more=>{
                let vuln=b.enemies.iter().any(|e|e.hp>0&&stacks(&e.powers,"Vulnerable")>1);
                if !vuln{x.bonus+=25;x.priority+=17;}
            }
            "PommelStrike"|"ShrugItOff"|"BattleTrance"|"Offering"|"BurningPact" if b.energy>x.cost=>{
                x.bonus+=13;x.priority+=16;
            }
            "Flex"|"RageCard"|"Armaments"|"OneTwoPunchCard" if attacks>=2=>x.priority+=24,
            "SetupStrikeCard"|"FightMe" if more=>x.bonus+=25,
            "FranticEscape" if self.countdown==0=>x.bonus-=100,
            _=>{}
        }
    }
}
