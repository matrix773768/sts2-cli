"""Alternate 25 by 5-bit ABI. Only called by explicitly bound wide profiles.
Ordinary tiers stay on the measured 16 by 8-bit ABI. Neither shares cache keys
or binary tags. No glyphs, per-instance prices, fifth target, or variable offers.
"""
from build1 import replace as patch
import re
def index(s):
    return re.sub(r'(trailing_zeros\(\)(?:\s*as usize)?\s*/\s*)8',r'\g<1>5',s)
def engine(files,local):
    y=patch(files['api.rs'],'INJURY..=AFTER|252)','INJURY..=AFTER|252|253)')
    y=patch(y,'        if self.n > TYPES {','''        if self.n>16 && (self.razor || !matches!(self.enemy,123|127|203)
            || self.cards[..self.n.min(TYPES)].iter().filter(|c|c.kind==253).count()!=1
            || self.cards[..self.n.min(TYPES)].iter().any(|c|c.kind==253 && (c.up,c.energy,c.hit,c.target)!=(0,3,25,1))
            || self.n>25 && self.cards[TYPES-1].kind!=36){return Err(Fault::Unsupported)}
        if self.n > TYPES {''')
    files['api.rs']=y
    # The engine uses the type count as a discard sentinel. Labels for
    # physical actions, selections and unordered sets are independent.
    for name in ('position','dealing','actions','items','effects','tickets','forced'):
        files[name+'.rs']=index(files[name+'.rs'])
    y=files['position.rs']
    y=patch(y,'a byte per equivalence class'.capitalize(),'Five bits per equivalence class')
    y=patch(y,'const TYPES: usize = 16;','const TYPES: usize = 25;')
    y=patch(y,'(b >> (8 * k)) as u8','((b >> (5 * k)) & 31) as u8')
    y=patch(y,'1u128 << (8 * k)','1u128 << (5 * k)')
    y=patch(y,'n += b as u8;\n        b >>= 8','n += (b & 31) as u8;\n        b >>= 5')
    y=patch(y,'assert!(count(*b, k) < 240);','assert!(k<TYPES && count(*b,k)<31);')
    files['position.rs']=y
    y=patch(files['dealing.rs'],'let q = if j == 15 { 0 } else { p >> (8 * (j - ix + 1)) };','let q=if j+1==TYPES{0}else{p>>(5*(j-ix+1))};')
    k='    if g.enemy==SOUL && m.state.x[INSERT]!=0{return insert_then_deal(g,m,physical_slots)}'
    y=patch(y,k,k+'\n    if m.state.x[FORK]==253{return jackpot(g,m,physical_slots)}')
    files['dealing.rs']=y+'\n'+local('jackpot')
    y=files['menu.rs']
    y=patch(y,'        let a = 1 + 4 * k as u8;','        let a = if k<16{1+4*k as u8}else{65+4*k as u8};')
    y=y.replace('buf[n] = 65 + j as u8;', 'buf[n] = if j<16{65+j as u8}else{149+j as u8};')
    k='    for a in (0u8..=97).rev() {'
    y=patch(y,k,'''    for j in (16..g.n).rev(){
        let c=g.cards[j];
        if s.x[CHOICE]!=0{
            let mask=match s.x[CHOICE]{CHOOSE_FUEL|THROW|REDRAW|ASH_CHOICE=>s.h,9|1..=3=>s.r,_=>panic!("inadmissible wide choice")};
            if count(mask,j)!=0{v[n]=149+j as u8;n+=1}
        }else if count(s.h,j)>0 && !locked(g,s,c) && !unplayable(c) && s.x[E]>=price(c,s,j){
            for t in 0..4{
                if if c.target==1{s.x[loc(HP,t)]>0}else{t==0}{
                    v[n]=65+4*j as u8+t as u8;n+=1
                }
            }
        }
    }
'''+k)
    files['menu.rs']=y
    y=files['actions.rs']
    y=patch(y,'    if act >= 102 && act!=121 {','    if (102..=120).contains(&act){')
    y=patch(y,'        1..=64 => Some((act as usize - 1) / 4),','''        1..=64 => Some((act as usize - 1) / 4),
        129..=164=>Some((act as usize-65)/4),''')
    y=patch(y,'if (65..82).contains(&act) || act==121 {','if (65..82).contains(&act) || act==121 || (165..=173).contains(&act){')
    y=patch(y,'        let k = act as usize - 65;','        let k = if act>=165{act as usize-149}else{act as usize-65};')
    y=patch(y,'    let cheap = act >= 88;','    let cheap = (88..=93).contains(&act);\n    let act=if act>=129{act-64}else{act};')
    y=patch(y,'        252=>(),','        252|253=>(),')
    k='    if !exhaust {\n        reserve_top(z);'
    y=patch(y,k,'''    if id==253 && !z.won(){
        assert_eq!((o.draw,z.x[FORK],c.up),(0,0,0));
        z.x[FORK]=253;o.draw=3;
    }
'''+k)
    y=y.replace('s.x[GLYPH + k] >= 48','k<16 && s.x[GLYPH + k] >= 48').replace('if s.x[GLYPH + k] > 0','if k<16 && s.x[GLYPH + k] > 0')
    files['actions.rs']=y
    y=patch(files['relics.rs'],'    let t = m.state.x[GLYPH + k];','    if k>=16{return}\n    let t = m.state.x[GLYPH + k];')
    y=patch(y,'    let t = s.x[GLYPH + k];','    if k>=16{return 0}\n    let t = s.x[GLYPH + k];')
    files['relics.rs']=y
    files['enemies.rs']=patch(files['enemies.rs'],'|| t.x[GLYPH + k] >> 4 == 5','|| k<16 && t.x[GLYPH + k] >> 4 == 5')
    y=files['effects.rs'].replace('z.x[MARK + j] = 0','if j<16{z.x[MARK + j]=0}')
    y=patch(y,'|| (s.x[GHOST + j / 8]', '|| j<16 && (s.x[GHOST + j / 8]')
    y=patch(y,'    z.h += one(dest) * n as u128','    assert!(n<=10);z.h += one(dest) * n as u128')
    files['effects.rs']=y
    y=patch(files['items.rs'],'    (s.x[STRIKE_MASK + k / 8]', '    k<16 && (s.x[STRIKE_MASK + k / 8]')
    files['items.rs']=patch(y,'.saturating_sub(s.x[MARK + k])','.saturating_sub(if k<16{s.x[MARK + k]}else{0})')
    # Keep every action on the canonical rule path.
    y=files['fast.rs']
    k='pub fn active(g: &Game, s: &State, ok: bool, a: u8) -> bool {'
    files['fast.rs']=patch(y,k,k+'\n    if g.n>16{return false}')
def host(y):
    y=index(y)
    y=y.replace('255u128 << (8 * k)','31u128 << (5 * k)').replace('255u128<<(8*k)','31u128<<(5*k)').replace('255u128 << (j * 8)','31u128 << (j * 5)').replace('255*one(j)','(31u128<<(5*j))')
    y=patch(y,'rows: [[i32; 16]; 16],','rows: [[i32; 16]; TYPES],')
    y=patch(y,'s.h.to_le_bytes().into_iter().map(i32::from).sum::<i32>()','i32::from(pile_n(s.h))')
    y=patch(y,'s.h.to_le_bytes().iter().map(|&k|k as i64).sum::<i64>()','i64::from(pile_n(s.h))')
    y=patch(y,'for h in bag.to_le_bytes(){','for j in 0..TYPES{let h=count(bag,j);')
    y=patch(y,'1..=64=>Some(((a as usize-1)/4,false)),','''1..=64=>Some(((a as usize-1)/4,false)),
        129..=164=>Some(((a as usize-65)/4,false)),''')
    y=patch(y,'let mut pick=[PorItem::default();19];\n    let mut value=[i32::MIN;19];','let mut pick=[PorItem::default();28];let mut value=[i32::MIN;28];')
    y=patch(y,'let mut focal=[[PorItem::default();16];5];','let mut focal=[[PorItem::default();TYPES];5];')
    y=patch(y,'Some((k,false))=>k,Some((_,true))=>16,','Some((k,false))=>k,Some((_,true))=>25,')
    y=patch(y,'_ if matches!(a,87|94..=97|119)=>18,_=>17,','_ if matches!(a,87|94..=97|119)=>27,_=>26,')
    y=patch(y,'if ix<16 && g.cards[ix].target==1{let j=if a>64{4}', 'if ix<TYPES && g.cards[ix].target==1{let j=if (102..=117).contains(&a){4}')
    return y

def short(files,local):
    """Use the remaining 3 bits in a pile for one inert singleton, Clumsy."""
    y=files['position.rs']
    y=patch(y,'const TYPES: usize = 25;','const TYPES: usize = 26;')
    y=patch(y,'assert!(k<TYPES && count(*b,k)<31);','assert!(k<TYPES && count(*b,k)<if k==25{1}else{31});')
    files['position.rs']=y
    files['actions.rs']=patch(files['actions.rs'],'(165..=173).contains(&act)','(165..=174).contains(&act)')
    files['dealing.rs']+='\n'+local('short')
def short_host(y):
    return patch(y,'let mut pick=[PorItem::default();28];let mut value=[i32::MIN;28];','let mut pick=[PorItem::default();29];let mut value=[i32::MIN;29];').replace('Some((_,true))=>25','Some((_,true))=>26').replace('119)=>27,_=>26','119)=>28,_=>27')
