// The additional slots below are public counters. Slugs resume the exact
// telegraphed move after their ally dies; the telegraph is not discarded.
const STUN:usize=44;
const FRAIL:usize=45;
const PET:usize=46;
const CLEANSE:u8=12;
// Flyconid checks the latest three committed enemy moves. If the
// cooldowns mask all three branches the engine takes the first one.
fn spores(y:&mut [u8;KEYS],m:u8)->u8{
    if y[0]>0{y[BOOST]+=2}else{y[BOOST]=0}
    y[FRAIL]=y[FRAIL].saturating_sub(1);
    if y[1]==0{y[PH]=0;return 0}
    y[28]=if m==0{3}else{y[28].saturating_sub(1)};
    y[29]=if m==1{2}else{y[29].saturating_sub(1)};
    if m==0{y[PV]+=2}
    if m==1{y[FRAIL]+=2}
    let mask=u8::from(y[28]==0)+2*u8::from(y[29]==0)+4*u8::from(m!=2);
    mask.max(1)
}
fn new_attack(i:u8,s:State,j:usize)->(u8,u8){
    let m=s.x[PH]as usize;
    match i{
        110=>if j==0{if m==0{(0,0)}else{(if m%2==1{8}else{14},1)}}
             else if m%3==1{(0,0)}else{(6+s.x[BOOST],1)},
        116=>if j==0{(4+s.x[BOOST],1)}else{[(0,0),(8,1),(13,1)][m]},
        115=>if j<2{(5,1)}else{[(0,0),(8,1),(13,1)][m]},
        114=>if j==0{(4+s.x[BOOST],1)}else{[(0,0),(9,1),(12,1)][m]},
        112=>[(7,2),(9,1),(18,1)][m],
        113=>if j==0{
            let k=s.x[BOOST];
            [(8+k,2),(7+k,2),(9+k,1)][m]
        }else if j==1&&m==4{(10,1)}else{(0,0)},
        111=>if j==1||(m!=1){(9,1)}else{(6,1)},
        107=>if s.x[STUN]!=0{(0,0)}else{
            let k=s.x[BOOST];[(9+k,1),(0,0),(3+k,2)][(m+j+s.x[28+j]as usize)%3]
        },
        108=>[(0,0),(14,1),(5,3)][m],
        109=>match s.x[SLIME+j]{
            5=>if s.x[TRACKED]==0{(0,0)}else{(1,9)},1=>if m%2==0{(0,0)}else{(16,1)},2=>(11,1),4=>if m%2==0{(8+s.x[BOOST],1)}else{(0,0)},3=>(if m%3==2{13}else{6},1),_=>unreachable!()
        },
        _=>unreachable!()
    }
}
fn new_turn(g:&Game,s:&mut State,m:u8){
    let y=&mut s.x;
    match g.enemy{
        110=>{
            if m==0&&y[0]>0{y[SLIME]=1}
            if m%3==1&&y[1]>0{y[BOOST]+=7}
            y[PH]=1+m%6;
        },
        113=>{
            if m<3{
                let pay=y[WALLET].min(20);y[WALLET]-=pay;y[TAKEN]+=pay;
                if m==1{y[PW]=2}
                if m==2{y[BOOST]+=2}
            }else{
                if m==4{y[2]=0;y[WEAK+2]=0;y[VUL+2]=0}
                y[PH]=4;
            }
        },
        112=>y[TANGLED]=u8::from(m==1),
        111=>{
            y[GATE]=0;
            if m==1&&y[SLIME]<5{y[1]=8;y[SLIME]+=1}
            if m==2{y[1]=0;y[VUL+1]=0;y[WEAK+1]=0;y[FOE_STR+1]=0}
            y[PH]=if m==1{2}else{1};
        },
        107=>{
            y[FRAIL]=y[FRAIL].saturating_sub(1);
            if y[STUN]!=0{y[STUN]=0;y[PH]=m}
            else{
                for j in 0..3{if y[j]>0&&(m as usize+j+y[28+j]as usize)%3==1{y[FRAIL]+=2}}
            }
        },
        108=>{
            if m==0{
                let k=(0..g.n).find(|&j|g.cards[j].kind==33).unwrap();
                for _ in 0..5{add(&mut s.r,k)}
                y[PW]=3;
            }
            y[PH]=if m==1{2}else{1};
        },
        109=>{
            y[PH]=(m+1)%6;y[FRAIL]=y[FRAIL].saturating_sub(1);
            if y[TRACKED]==0&&(0..3).any(|j|y[j]>0&&y[SLIME+j]==5){y[TRACKED]=1;y[FRAIL]+=2}
            for j in 0..3{
                if y[j]==0{continue}
                if y[SLIME+j]==4&&m%2==1{y[BOOST]+=3}
                if y[SLIME+j]==1 && m%2==0{y[SHIELD+j]=3}
                if y[SLIME+j]==3 && m%3!=2{y[SHIELD+j]=6}
            }
        },
        _=>unreachable!()
    }
}
fn clean_card(z:&mut State,k:usize){
    take(&mut z.b,k);z.x[USED]=1;
    if z.x[TOP]==(k+1)as u8{pop_top(z)}
    if z.x[WAIT]!=0{
        add(&mut z.r,z.x[WAIT]as usize-1);
        z.x[WAIT]=0;z.x[CHOICE]=0;
    }
}
fn summon(z:&mut State,k:usize,c:Card){
    z.x[PET]+=3+2*c.up;
    match size(z.b){
        0=>(),
        1=>clean_card(z,z.b.trailing_zeros()as usize/8),
        _=>{assert_eq!(z.x[TOP],0);z.x[CHOICE]=CLEANSE;z.x[WAIT]=k as u8+1}
    }
}
