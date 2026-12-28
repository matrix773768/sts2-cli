// Finite-battle alternatives. Candidate ranks only, never bounds.
// 'life' and 'hp' are public after the deterministic part of the segment.
// m.turn already paid the enemy attack. Its new hand has not yet been drawn.
fn forecast(g:&Game,f:Front,style:usize)->i64{
    let s=&f.m.state;
    let related=style>=3;
    let style=if related{style-2}else{style};
    assert!(physical(g,s));
    if s.won(){return 0}
    let x=&s.x;
    let mut left=i64::from(living(s));
    let e=g.enemy;
    let phase=x[12];
    let (attack,block)=telegraph(g,s);
    let base=(i64::from(attack)-i64::from(block)-i64::from(x[168])-i64::from(x[46])).max(0);
    let life=i64::from(x[120]);
    let energy=i64::from(x[18].min(7));
    let mut cards=i64::from((pile_n(s.h)+f.m.draw).min(10));
    if e==201 && x[375]>0{cards=cards.min(i64::from(x[375]==1))}
    let exhausted=if e==204{i64::from(x[380].min(5))}else{0};
    let power=(i64::from(x[17])+2*i64::from(x[145])-exhausted).clamp(-3,14);
    let items_left=i64::from(items(s));
    let live=HP.iter().filter(|&&j|x[j]>0).count()as i64;
    let mut setup=0;
    for (i,&j)in HP.iter().enumerate(){
        if x[j]>0{
            setup+=(i64::from(x[VUL[i]].min(2))*1720+i64::from(x[WEAK[i]].min(2))*1700)
                  .min(i64::from(x[j])*350);
        }
    }
    // Life pressure ahead of the next attack. An already-fatal hit is
    // handled by the exact rule transition, including any extra self-cost.
    let burst=energy.min(cards);
    let pace=(6+power).clamp(3,13);
    let shield=(burst*3+(cards-3).clamp(0,2)-exhausted).max(0);
    let default_rate=match e{120=>355,121|123|127=>325,122=>470,201=>435,202=>345,
                              203=>385,204=>505,205=>445,206=>248,_=>365};
    let mut danger=(live-1).max(0)*3050;
    if e==128 && phase<2{
        if related{
            // Four distinct draws from 18..22 imply E[sum]=80.
            // Maintain the crowd term through the unobserved spawn.
            left+=80;
            danger+=3*3050;
            if x[0]!=0 {
                // The next attack or the three future infections plus
                // additional turns for each subsequent host cycle.
                danger+=if phase==0{8400}else{3900}
            }else{danger+=2400}
        }else{left+=45}
    }
    if e==202{
        // Surviving followers stop on priest death. Their danger grows
        // with priest HP, but they are not terminal objectives.
        let priest=i64::from(x[2]);
        let extra=(left-priest)*priest.min(130)/160;
        left=priest+extra;
        danger=danger*priest.min(50)/50;
    }
    if e==205{left+=i64::from(x[378])*7}
    if e==206{
        // Steam is public, including the locked explosion damage. While the
        // giant is still active an earlier lethal avoids additional steam.
        let steam=i64::from(x[381]);
        if phase>=6 {
            let mut wound=(steam-8).max(0);
            if phase==7{
                wound=if f.m.turn{(base-shield).max(0)}else{(base-burst*4).max(0)};
            }
            let risk=if style>=2{(wound+6-life).clamp(0,12)*3900}else{0};
            return (wound*1000+risk-items_left*2000).max(0)
        }
        let turns=(left*6/(pace*26)).clamp(0,12);
        danger+=((if steam==0{20}else{steam})-9+turns*3)*1000;
        // The recovery turn heals up to 15. Reaching the stun avoids it.
        if phase==3{danger+=3200}
    }
    if e==201 {
        if x[376]>0{danger+=(left-160).clamp(0,90)*115+4700;}
        if matches!(phase,2|3){danger-=4800}
        if x[375]>0{danger+=2900}
    }
    if e==123 && x[66]!=0 && left>75{danger+=(left-75).min(54)*158;}
    if e==203 && x[379]>0{danger+=4800}
    if e==204 && phase<4{danger-=i64::from(3-phase)*4550}
    let rate=default_rate*7/(7+power).max(4);
    let mut fee=left*rate+danger-setup-items_left*1850;
    if f.m.turn{
        let expected_loss=(base-shield).max(0);
        let t=if left<burst*pace{85}else{445};
        fee+=t*expected_loss-200*(10-base).clamp(0,10)
              -(energy-3)*2470-(cards-5)*530;
    }else{
        let burn=(base-shield).max(0);
        fee+=990*burn-2180*burst-(cards-burst).clamp(0,5)*350;
        if x[FORK]!=0{fee-=1350}
    }
    if x[15]!=0{fee+=1350}
    if x[16]!=0{fee+=2150}
    if x[45]!=0{fee+=1000}
    fee=fee.max(0);
    if style>=2 && x[121]!=0{
        // Smooth local danger, to avoid a 128-HP jump caused by rounding
        // an estimate across the life boundary. No change to actual deaths.
        let proximity=(fee-life*1000+14000).clamp(0,28000);
        fee+=proximity*13/10;
        let exposure=base-shield-life;
        if exposure>=-3 && left>burst*pace{fee+=(exposure+4).min(13)*1650}
    }
    fee
}
impl Search2<'_>{
    fn bill(&mut self,f:Front)->f64{
        if self.cfg.leaf==0||!physical(self.data.p.game,&f.m.state)||f.m.state.won(){
            return self.data.price(f)as f64
        }
        let at=Instant::now();
        let y=forecast(self.data.p.game,f,self.cfg.leaf);
        self.data.stats.net_calls+=1;
        self.data.stats.net_ns+=at.elapsed().as_nanos();
        f.spent as f64*1000.+y as f64
    }
}
