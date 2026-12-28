"""Two simultaneous grants with different sources. No new ticket in the decision key."""
from build1 import replace as patch
def engine(files,local):
    y=files['generation.rs']
    k='fn give(g: &Game, mut s: State, id: u8) -> Result<State, Fault> {'
    y=patch(y,k,k+'\n    if mixed(&s) {return blade_grant(g,s,id)}')
    k='    if pair_domain(&s){\n        if den!=33'
    y=patch(y,k,'''    if mixed(&s) && den==WHITE_DEALS {
        if s.x[PAIR_CARD]!=0 || s.x[VAPOR]!=0 || s.x[LIVE]>33{return Err(Fault::Unsupported)}
        s.x[VAPOR]=s.x[LIVE];
        s.x[CHOICE]=OFFER_CHOICE;
        s.x[LIVE..LIVE+3].copy_from_slice(&menu_at(ticket,51,127)?);
        return Ok(s)
    }
'''+k)
    k='    s.x[LIVE..LIVE + 3].fill(0);'
    y=patch(y,k,k+'''
    if mixed(&s){s.x[LIVE]=s.x[VAPOR];s.x[VAPOR]=0}''')
    y=patch(y,'if size(s.h)>=10 || s.x[CHEAP]!=0 || (j<g.n','if size(s.h)>=10 || (s.x[CHEAP]!=0 && !mixed(s)) || (j<g.n')
    y=patch(y,'if !(1..=12).contains(&v.n)||g.n<v.n','if !(1..=12).contains(&v.n) && !mixed(s)||g.n<v.n')
    y=patch(y,'for id in [s.x[LIVE],s.x[PAIR_CARD]]{','''let a=if mixed(s)&&s.x[CHOICE]==OFFER_CHOICE{s.x[VAPOR]}else{s.x[LIVE]};
    for id in [a,s.x[PAIR_CARD]]{''')
    y=patch(y,'        let c=attack_at(id)?;','        let c=if mixed(s){result_at(id)?}else{attack_at(id)?};')
    y=patch(y,'for _ in 0..if c.kind==17{2}else{1}{','for _ in 0..if c.kind==17 && !mixed(s){2}else{1}{')
    y=patch(y,'    let c=attack_at(id)?;\n    if s.x[LIVE]==0','''    let c=if mixed(&s){
        let a=s.x[LIVE];
        if !matches!(id,1..=33|128..=178) || a!=0 && (a>=128)==(id>=128){
            return Err(Fault::Unsupported)
        }
        result_at(id)?
    }else{attack_at(id)?};
    if s.x[LIVE]==0''')
    files['generation.rs']=y+'\n'+local('mixed')
