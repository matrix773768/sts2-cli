"""A different bag code for recurring common generation. Not wire compatible with W."""
from build1 import replace as patch
import re
import itertools
WIDTH=[4]*12+[2,2,1,1]+[6]+[4]*7+[3,1,1,1,1,1,4]+[1 if i in (2,6)else 2 for i in range(14)]+[1,1]
POS=list(itertools.accumulate([0]+WIDTH))[:-1]
assert sum(WIDTH)==128 and len(WIDTH)==47
def wire(y):
    return patch(y,'if (236..252).contains(&game.cards[j].kind) {','if (236..252).contains(&game.cards[j].kind) && !(j==26 && game.cards[j].kind==251){')
def convert(y):
    y=re.sub(r'(\b[\w.]+)\.trailing_zeros\(\)\s*as usize\s*/\s*5',r'first_h(\1)',y)
    y=re.sub(r'(\b[\w.]+)\.trailing_zeros\(\)\s*/\s*5',r'(first_h(\1)as u32)',y)
    y=re.sub(r'31u128\s*<<\s*\(\s*(?:5\s*\*\s*([jk])|([jk])\s*\*\s*5)\)',lambda m:'mask_h('+(m[1]or m[2])+')',y)
    return y
def engine(files,local):
    z=local('hello_layout')
    for f,a in [('WIDTH',WIDTH),('POS',POS),('ACCESS',[j for j,n in enumerate(WIDTH)for i in range(n)])]:
        z=patch(z,'/* '+f+' */',','.join(map(str,a)))
    y=files['position.rs']
    y='use crate::*;\n'+z+y[y.index('// Keep the wire codes'):]
    y=patch(y,'#[derive(Clone, Default)]\npub struct Game {','''impl Default for Game{
    fn default()->Self{Self{enemy:0,n:0,cards:[Card::default();TYPES],strikes:0,razor:false,plus:[Card::default();TYPES],bins:[0;TYPES]}}
}
#[derive(Clone)]
pub struct Game {''')
    files['position.rs']=y
    y=files['api.rs']
    i=y.index('        if self.n>16 && (self.razor')
    j=y.index('        if self.n > TYPES {',i)
    files['api.rs']=patch(y[:i]+'        if !seeded(self){return Err(Fault::Unsupported)}\n'+y[j:],'INJURY..=AFTER|252|253)','INJURY..=AFTER|252|253|WELCOME|255)')
    y=files['dealing.rs']
    i=y.index('        let j = p.trailing_zeros() as usize / 5 + ix;')
    j=y.index('        for a in 0..=c.min(k) {',i)
    y=y[:i]+'''        let j=first_h(p);
        let c=count(p,j);
        let q=p&!mask_h(j);
        debug_assert!(ix<=j);
'''+y[j:]
    k='pub fn branches(g: &Game, m: Move, physical_slots: bool) -> (u64, Vec<(State, u64)>) {'
    y=patch(y,k,k+'''
    if m.turn && m.state.x[HELLO]>0 && !m.state.won() && !defeated(&m.state.x){
        return common_deal(g,m,physical_slots)
    }
    old_deal(g,m,physical_slots)
}
fn old_deal(g:&Game,m:Move,physical_slots:bool)->(u64,Mass){''')
    files['dealing.rs']=y+'\n'+local('hello')
    y=files['listeners.rs']
    k='    if c.kind==SPEAR'
    files['listeners.rs']=patch(y,k,'''    // Restricted action list, after observation. All twenty draws
    // including both declined cards stay in every later bag.
    if matches!(c.kind,98|HAVOC){return true}
    if c.kind==PLAN_CARD && !allow_cut(&s){return true}
'''+k)
    y=patch(files['items.rs'],'if k<16{s.x[MARK + k]}else{0}','h_cut(k,&s.x)')
    files['items.rs']=y
    y=patch(files['powers.rs'],'matches!(k,8|37|49|','matches!(k,WELCOME|8|37|49|')
    files['powers.rs']=patch(y,'        123 => (RECOVER, 1),','        WELCOME => (HELLO,1),\n        123 => (RECOVER, 1),')
    y=patch(files['actions.rs'],'PLAN_CARD => discount_hand(g, z)','PLAN_CARD => h_discount(g, z)')
    y=patch(y,'HATCHET => z.x[RETURNING]','HATCHET|255 => z.x[RETURNING]')
    y=patch(y,'129..=164=>Some((act as usize-65)/4)','129..=198=>Some(h_slot(act))')
    y=patch(y,'(165..=174).contains(&act)','(200..=230).contains(&act)')
    y=patch(y,'if act>=165{act as usize-149}','if act>=200{act as usize-184}')
    y=patch(y,'let act=if act>=129{act-64}else{act};','let act=if act>=181{1+4*(act-152)}else if act>=129{act-64}else{act};')
    files['actions.rs']=y
    y=patch(files['menu.rs'],'let a = if k<16{1+4*k as u8}else{65+4*k as u8};','let a=h_play(k,0);')
    y=y.replace('149+j as u8','184+j as u8')
    y=patch(y,'count(s.h,j)>0 && !locked(g,s,c)','count(s.h,j)>u8::from(s.x[CHEAP]as usize==j+1) && !locked(g,s,c)')
    files['menu.rs']=patch(y,'v[n]=65+4*j as u8+t as u8','v[n]=h_play(j,t as u8)')
    for name in ('position','dealing','actions','items','effects','tickets','forced'):
        key=name+'.rs';files[key]=convert(files[key])
def host(y):
    y=convert(wire(y))
    y=patch(y,'129..=164=>Some(((a as usize-65)/4,false))','129..=198=>Some((h_slot(a),false))')
    y=patch(y,'let mut pick=[PorItem::default();29];let mut value=[i32::MIN;29];','let mut pick=[PorItem::default();50];let mut value=[i32::MIN;50];')
    y=patch(y,'Some((_,true))=>26,','Some((_,true))=>47,')
    y=patch(y,'119)=>28,_=>27,','119)=>49,_=>48,')
    y=patch(y,'if (102..=117).contains(&a){4}else{usize::from(a-1)%4}', 'if (102..=117).contains(&a){4}else if a>=181{0}else{usize::from(a-1)%4}')
    # Only refuse before replacing a quote. The observer remains exact.
    k='                if self.cfg.mode>=6 && g.enemy==201'
    y=patch(y,k,'''                if h.m.turn && h.m.state.x[HELLO]>0 {
                    let n=pile_n(h.m.state.b);
                    let (n,r)=if n<h.m.draw{(pile_n(h.m.state.r),h.m.draw-n)}else{(n,h.m.draw)};
                    let k=r.min(n);
                    let bound=(1..=k).fold(20u64,|v,j|v*u64::from(n-j+1)/u64::from(j));
                    if bound>275_000{self.z.miss=6;self.z.law+=inner;
                        self.z.prep+=time.elapsed().as_nanos()-inner;return None}
                }
'''+k)
    return y
