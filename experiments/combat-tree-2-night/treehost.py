"""Wire-in for search only. Baseline commands stay available in every host."""
from build1 import replace as patch
def library(files,read):
    files['lib.rs']+='\nmod look;pub use look::*;\n'
    files['look.rs']=read('look')
    # Non-causal counter of direct enemy intents actually resolved. Includes
    # blocked hits and stops on a death/reaction. No state byte is consumed.
    f=patch(files['position.rs'],'pub struct Move {','pub struct Move {\n    pub incoming:u16,')
    files['position.rs']=patch(f,'            turn: false,','            turn: false,incoming:0,')
    k='            let saved = d.min(o.state.x[WUPPY]);'
    files['health.rs']=patch(files['health.rs'],k,'            o.incoming+=u16::from(d);\n'+k)
def extend(v,read,options):
    v=patch(v,'        turn: false,','        turn: false,incoming:0,')
    funcs=['por']
    extra='"por"=>por_bench(&g,initial,&net,&mut x),'
    if 'vine' in options:
        funcs+=['choice','slab','law','vine','lane','outreach','pressure','print','follow','level']
        extra+='\n            "level"=>level(&g,initial,&net,&mut x), "follow"=>follow(&g,initial,&net,&mut x), "vine"|"grove"|"judge"=>grove(&g,initial,&net,cmd,&mut x),'
    if "denser" in options:
        funcs.append('small')
        v=denser(v)
    k='pub(super) fn execute(){'
    v=patch(v,k,'\n'.join(map(read,funcs))+'\n'+k)
    return patch(v,'            "cross"=>cross(&g,initial,&net,&mut x),', '            '+extra+'\n            "cross"=>cross(&g,initial,&net,&mut x),')

def denser(v):
    lhs,t=v.split("struct Propose<'a> {")
    mid,r=t.split("fn path9(")
    mid=patch(mid,'seen: HashMap<State, u32>,','seen: Seen2,')
    mid=patch(mid,'seen: HashMap::default(),','seen: Seen2::default(),')
    mid=patch(mid,'self.seen.get(&s).is_some_and(|&v| v <= paid)','self.seen.duplicate(&s,paid)')
    mid=patch(mid,'        self.seen.insert(s, paid);','')
    mid=patch(mid,'let mut distinct = HashMap::<Move, usize>::default();','let mut distinct=vec![0usize;(2*self.queue.len()+1).next_power_of_two()];')
    mid=patch(mid,'if let Some(&i) = distinct.get(&v.f.m) {','if let Some(i)=offer_slot(&mut distinct,&v,&pool){')
    mid=patch(mid,'                distinct.insert(v.f.m, pool.len());','')
    lhs=patch(lhs,'struct Offer {','struct Offer {\n    base0:i32,')
    lhs=patch(lhs,'    Offer {\n        f,','''    // Remove exactly the style-2 overlap and energy terms. The
    // fields used for tie-breaking and all other ranks do not change.
    let base0=base-hp*single-extra*overlap+available*px*5-shield*px.min(40);
    Offer {
        base0,
        f,''')
    mid=patch(mid,'for v in &mut self.queue { *v=offer(self.game,&s,v.f,0); }','for v in &mut self.queue { v.base=v.base0; }')
    mid=patch(mid,'if let Some(v)=self.win {self.win=Some(offer(self.game,&s,v.f,0));}','if let Some(v)=self.win.as_mut(){v.base=v.base0;}')
    return lhs+"struct Propose<'a> {"+mid+"fn path9("+r
