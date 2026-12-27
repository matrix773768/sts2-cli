// Second observation layout, same neural width. No teacher call in the encoder.
// Use the 32 old low-rank zone products for current effects and potion classes.
// Keep the per-zone printed totals. The anchor is still fixed at entry.
thread_local!{static ENHANCED:std::cell::Cell<bool>=const{std::cell::Cell::new(false)};}
fn extended(g:&Game,m:Move,v:&mut Feature){
    let s=&m.state;
    let x=&s.x;
    let pair=match x[26]{
        12=>[3,1],13=>[3,8],20=>[18,19],22=>[21,6],k=>[k,x[SECOND_POTION]]
    };
    let mut pots=[0.;12];
    for k in pair{
        if k==0{continue;}
        pots[match k{
            1=>0,2|37=>1,3|7|40=>2,6|31|32=>3,4|39=>4,8|9|18|44|49=>5,
            11|30=>6,24|19=>7,25|26|34|47|48=>8,28|29|43=>9,21|46=>10,_=>11
        }]+=1.;
    }
    v[104..116].copy_from_slice(&pots);
    for (i,j) in [21,31,32,33,34,35,39,71,83,110,135,145,146,150,151,160,162,187,220,288].iter().enumerate(){
        v[116+i]=x[*j] as f32;
    }
    v[102]=pots.iter().sum();
    v[103]=m.after.min(16) as f32;
    let mut multi=0;
    let mut demand=0;
    for j in 0..5 {
        let hp=x[HP[j]] as i32;
        for k in 0..j {multi+=hp.min(x[HP[k]] as i32)}
        demand+=hp+(x[[3,4,5,58,EXTRA_HP+1][j]] as i32).min(hp);
    }
    // Replace sparse identity counts with zone-dependent energy thresholds,
    // available fuel, incoming load and decay-aware resources.
    let mut fuel=[0.;3];
    let mut ready=[0.;3];
    let mut redraw=[0.;3];
    for (zone,mut b) in [s.h,s.b,s.r].into_iter().enumerate(){
        while b!=0{
            let k=b.trailing_zeros() as usize/8;
            let count=(b>>(8*k)&255) as f32;
            b&=!(255u128<<(8*k));
            let c=g.cards[k];
            let usable=zone!=0 || c.energy<=x[18] || x[38] as usize==k+1;
            if usable{
                fuel[zone]+=count*(c.hit as f32+if c.hit>0{x[17] as f32}else{0.})/(c.energy.max(1) as f32);
                ready[zone]+=count*(c.block as f32+if c.block>0{x[32] as f32}else{0.})/(c.energy.max(1) as f32);
            }
            if matches!(c.kind,6|7){redraw[zone]+=count;}
        }
        let z=40+zone*16;
        v[z+5]=fuel[zone];
        v[z+6]=redraw[zone];
        v[z+12]=ready[zone];
    }
    v[50]=multi as f32;
    v[66]=demand as f32;
    v[82]=(x[17] as f32-x[187] as f32).max(0.);
    v[55]=(v[100]-ready[0]).max(0.);
    v[71]=x[27] as f32;
    v[87]=f32::from(generation_mass(&m).is_some());
}
