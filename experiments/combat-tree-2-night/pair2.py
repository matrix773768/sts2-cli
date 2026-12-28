"""Pair grant variant. Only for the whitelisted solo Matriarch task."""
from build1 import replace as patch
def engine(files,local):
    s=files['generation.rs']
    k='pub fn generation_view(g: &Game, s: &State) -> Result<Option<Game>, Fault> {'
    s=patch(s,k,k+'''
    if pair_domain(s){return pair_view(g,s).map(Some)}''')
    k='    let mut s = m.state;\n    s.x[FORK] = 0;\n    if s.x[LIVE] != 0 || s.x[CHEAP] != 0 {'
    s=patch(s, k,'''    let mut s = m.state;
    s.x[FORK] = 0;
    if pair_domain(&s){
        if den!=33 || m.draw!=0{return Err(Fault::Unsupported)}
        return blade_grant(g,s,ticket as u8+1)
    }
    if s.x[LIVE] != 0 || s.x[CHEAP] != 0 {''')
    files['generation.rs']=s+'\n'+local('pair')
    # Action 93 is normally for a fourth target. This variant is restricted
    # to a fight with just target zero. Same print, same price uses one action.
    s=files['menu.rs']
    k='        if count(s.h, k) <= u8::from(free) || price(c, s, k) > s.x[E] {'
    s=patch(s,k,'''        let extra=pair_domain(&s)&&s.x[PAIR_FREE]==1+k as u8;
        if extra && !free && grant_cost(s,c)<=s.x[E]{buf[n]=93;n+=1}
        if count(s.h, k) <= u8::from(free)+u8::from(extra) || price(c, s, k) > s.x[E] {''')
    k='            93 => {'
    s=patch(s,k,'''            93 if pair_domain(&s) => {
                let j=s.x[PAIR_FREE];
                s.x[CHOICE]==0 && j!=0 && j!=s.x[CHEAP] && {
                    let c=printed(g,s,j as usize-1);
                    !locked(g,s,c) && grant_cost(s,c)<=s.x[E] && !unplayable(c)
                }
            }
'''+k)
    k='                    && count(s.h, k) > u8::from(s.x[CHEAP] == k as u8 + 1)'
    s=patch(s,k,k+'+u8::from(pair_domain(&s)&&s.x[PAIR_FREE]==k as u8+1)')
    files['menu.rs']=s
    s=files['actions.rs']
    k='    let mut m=unordered_action(g,s,act);'
    s=patch(s,k,'''    let mut s=s;let mut act=act;
    let two=pair_domain(&s);
    if two && act==93{
        assert!(s.x[PAIR_FREE]!=0 && s.x[CHEAP]!=s.x[PAIR_FREE]);
        s.x.swap(CHEAP,PAIR_FREE);act=88;
    }
    let mut m=unordered_action(g,s,act);
    if two && m.state.x[PAIR_FREE]!=0{
        let t=&mut m.state;let k=usize::from(t.x[PAIR_FREE])-1;
        if m.turn || count(t.h,k)==0{t.x[PAIR_FREE]=0}
        else if t.x[CHEAP]==0{t.x.swap(CHEAP,PAIR_FREE)}
    }''')
    files['actions.rs']=s
def host(s):
    k='        88..=90|93|120=>Some((usize::from(s.x[38])-1,true)),'
    s=patch(s,k,'''        93 if s.x[377]==204 && s.x[381]>0 && s.x[383]!=0=>Some((usize::from(s.x[383])-1,true)),
'''+k)
    k='count(s.h,k)-u8::from(s.x[38]==k as u8+1)'
    return patch(s,k,k+'-u8::from(s.x[377]==204 && s.x[381]>0 && s.x[383]==k as u8+1)')
