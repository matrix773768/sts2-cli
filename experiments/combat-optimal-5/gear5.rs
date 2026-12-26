// Typed consumables, player effects and card-local pricing. Turning a physical
// entity free is a tag, not a global discount for the equivalence class.
const THORNS:usize=31;
const DEX:usize=32;
const SPEED:usize=33;
const RITUAL:usize=34;
const RAGE:usize=35;
const SETUP:usize=36;
const STOMP:usize=37;
const CHEAP:usize=38;
const VIGOR:usize=39;
const LETTER:usize=40;
const DUMMY:usize=41;
const STRIKE_MASK:usize=42;
const MEMORY_CHOICE:u8=10;
const ASH_CHOICE:u8=11;
const FIRE:u8=2;
fn has_strike(s:State,k:usize)->bool{(s.x[STRIKE_MASK+k/8]>>(k%8))&1!=0}
fn price(c:Card,s:State,k:usize)->u8{
    if s.x[SKILL_GRANT]==k as u8+1||s.x[POWER_GRANT]==k as u8+1{return 0}
    if matches!(c.kind,WIND|CASCADE){return s.x[E]}
    if s.x[NEXT_FREE]>0&&c.hit!=0{return 0}
    let base=if c.kind==27{c.energy.saturating_sub(s.x[STOMP].saturating_sub(1))}else{c.energy};
    base.saturating_sub(s.x[MARK+k])+if c.hit!=0{s.x[TANGLED]}else{0}
}
fn memory(z:&mut State,k:usize){
    if size(z.h)<10{
        take(&mut z.r,k);add(&mut z.h,k);
        z.x[CHEAP]=1+k as u8;
    }
    z.x[CHOICE]=0
}
fn consume(z:&mut Move,a:u8){
    let s=&mut z.state;
    let mut kind=s.x[POT];assert!(kind>0);s.x[POT]=0;
    if let Some((a0,a1))=pair(kind){
        if a==87||a==91{kind=a1;s.x[POT]=a0}else{kind=a0;s.x[POT]=a1}
    }
    if s.x[BUCKLE]>0&&s.x[POT]==0{s.x[DEX]+=2;s.x[BUCKLE]=0}
    if a==83||a==91{return}
    match kind{
        1=>for k in 0..4{s.hit(k,10)},
        2=>s.hit(if a==92{3}else{(a-84)as usize},20),
        3=>s.x[D]+=12,
        4=>s.x[THORNS]+=3,
        5=>s.x[RITUAL]+=1,
        6=>s.x[DEX]+=2,
        7=>{s.x[SPEED]+=5;s.x[DEX]+=5},
        8=>if s.x[NO_DRAW]==0{z.draw=3},
        9=>match size(s.r){
            0=>(),1=>memory(s,s.r.trailing_zeros()as usize/8),
            _=>s.x[CHOICE]=MEMORY_CHOICE
        },
        10=>if s.h!=0{s.x[CHOICE]=ASH_CHOICE},
        11=>s.x[STR]+=2,
        24=>s.x[E]+=2,
        14=>s.x[STEW]=1,
        21=>{s.x[DUPLICATE]+=1},
        17=>{s.x[D]+=10;s.x[BANK]+=10},
        18=>match size(s.b){
            0=>(),1=>extract(s,s.b.trailing_zeros()as usize/8),
            _=>s.x[CHOICE]=FORESEE
        },
        19=>{s.x[E]+=1;s.x[RADIANCE]+=3},
        16=>{s.x[CLARITY]=3;if s.x[NO_DRAW]==0{z.draw=1}},
        15=>{s.x[E]+=1;if s.x[NO_DRAW]==0{z.draw=2}},
        _=>unreachable!()
    }
}
fn drink_menu(s:State,v:&mut[u8;96],mut n:usize)->usize{
    if s.x[POT]!=0{
        if s.x[POT]==FIRE{
            for j in 0..4{if s.x[loc(HP,j)]>0{v[n]=if j==3{92}else{84+j as u8};n+=1}}
        }else if s.x[POT]!=FAIRY{v[n]=82;n+=1}
        v[n]=83;n+=1;
        if pair(s.x[POT]).is_some(){v[n]=87;v[n+1]=91;n+=2}
    }
    n
}
const FAN:usize=47;
fn skill(c:Card)->bool{c.hit==0 && !matches!(c.kind,3|8|25|33|36|37|49|53|54|HUNGER|FEEL_NO_PAIN|STONE_ARMOR|DEMON_FORM|PYRE|CRUELTY|RUPTURE|FASTEN|PERSIST|DOUBLE_GUARD|RETALIATE|PROWESS|ETERNAL)}
fn locked(g:&Game,s:State,c:Card)->bool{
    if c.kind==CLASH{return (0..g.n).any(|i|count(s.h,i)>0&&g.cards[i].hit==0)}
    g.enemy==111&&s.x[GATE]!=0&&skill(c)
}
fn collapse(g:&Game,s:&mut State){
    if g.enemy==110&&s.x[0]==0{s.x[SLIME]=0}
    if (g.enemy==111||g.enemy==FOG)&&s.x[0]==0{s.hit(1,255)}
}
fn watch_card(z:&mut State,c:Card){
    if skill(c) && z.x[LETTER]>0{
        z.x[LETTER]+=1;
        if z.x[LETTER]==4{
            z.x[LETTER]=1;
            for k in 0..4{z.hit(k,5)}
        }
    }
    if c.hit!=0{
        if c.kind!=44{z.x[D]+=z.x[RAGE]}
        if z.x[FAN]>0{
            z.x[FAN]+=1;
            // Block is granted after a pending card selection.
        }
        if z.x[STOMP]>0{z.x[STOMP]=(1+z.x[STOMP]).min(4)}
    }
}
fn fan(z:&mut State){if z.x[FAN]==4{z.x[FAN]=1;z.x[D]+=4}}
fn burn(z:&mut State){
    if z.x[INFERNO]>0{for j in 0..4{z.hit(j,z.x[INFERNO]);}}
}
fn settle(y:&mut [u8;KEYS]){
    y[STR]-=y[SETUP];y[SETUP]=0;y[RAGE]=0;y[STR]+=y[RITUAL];
    y[DEX]-=y[SPEED];y[SPEED]=0;y[STOMP]=y[STOMP].min(1);
    y[TWICE]=0;y[GIANT]=y[GIANT].saturating_sub(1);
    y[SKILL_GRANT]=0;y[POWER_GRANT]=0;
    y[CHEAP]=0;y[FAN]=y[FAN].min(1);y[LETTER]=y[LETTER].min(1);
}
fn thorns(s:State,m:&mut Move,i:u8){
    if s.x[THORNS]==0&&s.x[HEAT]==0{return}
    let mut raw=0u16;
    for j in 0..4{
        m.state.x[loc(SHIELD,j)]=0;
        let(d,n)=intent_damage(i,s,j);
        for _ in 0..n{
            if m.state.x[loc(HP,j)]==0{break}
            raw+=d as u16;
            m.state.hit(j,s.x[THORNS]+s.x[HEAT])
        }
    }
    m.cost=raw.saturating_sub(s.x[D]as u16).try_into().unwrap();
}
