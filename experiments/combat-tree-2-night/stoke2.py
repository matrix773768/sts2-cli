"""Typed ordered grants, exact ticket decoder, implicit product support."""
from build1 import replace as patch
def engine(files,local):
    files['api.rs']=patch(files['api.rs'],'|BOLAS|DISTRACT)','|BOLAS|DISTRACT|SHELVED)')
    files['listeners.rs']=patch(files['listeners.rs'],'if c.kind==SHELVED{return true}','if stoke_lock(&s,c){return true}')
    v=files['generation.rs']
    k='    if s.x[ROOM]==197&&s.x[378]!=0'
    v=patch(v,k,'    if s.x[ROOM]==STOKE_ROOM&&s.x[378]!=0{return stoke_view(g,s).map(Some)}\n'+k)
    k='        ACID=>Some(ACID_COUNT),'
    v=patch(v,k,k+'\n        217..=220=>stoke_size(m).map(|n|78u64.pow(n as u32)),')
    k='    if den==ACID_COUNT{'
    files['generation.rs']=patch(v,k,'    if let Some(n)=stoke_size(&m){return stoke_open(g,s,ticket,n)}\n'+k)+'\n'+local('stoke')
    k='        DISTRACT=>{'
    files['actions.rs']=patch(files['actions.rs'],k,'''        SHELVED=>{
            assert_eq!(z.x[ROOM],STOKE_ROOM);
            let n=size(z.h);
            assert!(n<=4 && z.x[378]==0 && c.up==0);
            while z.h!=0{
                let j=z.h.trailing_zeros()as usize/8;
                assert_eq!(lose_card(g,z,j),0);
            }
            if n!=0{z.x[FORK]=216+n}
            // The native print has no Exhaust keyword. Only the hand goes.
            exhaust=false
        }
'''+k)
    # Never build a giant vector by mistake. Use rank/unrank or the streaming
    # planner on 3+ draws, including in standalone validation.
    k='    if let Some(d) = generation_mass(&m) {'
    files['dealing.rs']=patch(files['dealing.rs'],k,k+'\n        assert!(stoke_size(&m).unwrap_or(0)<=2,"use a Stoke ticket");')
def wire(v):
    # 249 is alias-of-13 only at index 14 or 15. The smaller Stoke domain
    # has at most twelve initial slots.
    k='if (236..251).contains(&game.cards[j].kind) {'
    return patch(v,k,'if (236..251).contains(&game.cards[j].kind) && (j>13 || game.cards[j].kind!=249) {')
def driver(v):
    k='    if cmd=="acid"{'
    return patch(wire(v),k,'''    if cmd=="stoke"{
        let a=num(&mut x);
        if !m1[..n].contains(&a){return Err("illegal")}
        let ticket:u64=num(&mut x);
        let m=play(&game,s,a);
        let count=stoke_size(&m).ok_or("wrong-source")?;
        let t=reveal_generation(&game,m,ticket).map_err(|_| "stoke-source")?;
        return Ok(format!("{count} {}",write_state(t)))
    }
'''+k)
def host(v,local):
    v=wire(v)
    v=patch(v,'let raw = m.draw as i32;', 'let raw = stoke_size(m).unwrap_or(m.draw) as i32;')
    v=patch(v,'let mut cards=i64::from((pile_n(s.h)+f.m.draw).min(10));', 'let mut cards=i64::from((pile_n(s.h)+stoke_size(&f.m).unwrap_or(f.m.draw)).min(10));')
    key='    fn compressed_dose(&mut self,i:usize,j:usize)->Option<Vec<Credit>>{'
    v=patch(v,key,local('embers')+'\n'+key)
    key='        if self.cfg.study&65536!=0 && f.m.state.x[377]==197'
    v=patch(v,key,'''        if let Some(n)=stoke_size(&f.m){
            if !matches!(self.cfg.mode,10|16) || self.cfg.por==0 || n>2 && self.cfg.groups==0{
                self.z.miss=6;return None
            }
            return self.embers(i,j,n)
        }
'''+key)
    return v
