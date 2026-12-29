use spire_engine::public::CardFact;
use super::draw::{Share,CHECK};
pub fn direct(r:&mut Facts,c:&CardFact,z:u32,pos:u32,count:i32,kept:bool){
    let id=&c.kind;
    let mut variant=if kept{1}else{0};
    let mut hash=|j:u32,a:V|{
        variant=pair(variant,compound(&a));
        r.term(1,5100+j,pair(variant,name(id)),count as f32);
    };
    if !c.cost_modifiers.is_empty(){hash(0,json!(&c.cost_modifiers))}
    if !c.enchantments.is_empty(){hash(1,json!(&c.enchantments))}
    if !c.variables.is_empty(){hash(2,json!(&c.variables))}
    if c.replay!=0{hash(3,json!(c.replay))}
    for (j,a)in [(4,&c.affliction),(5,&c.keywords),(6,&c.tags)]{
        if a!="None"&&a!="CardTags(0)"{hash(j,json!(a))}
    }
    let target=match c.target.as_str(){"Self_"|"Self"|"None"=>0,"Enemy"=>1,"AllEnemies"=>2,x=>name(x)};
    r.card(z,pos,id,count,i32::from(c.level),c.cost,i32::from(c.base_cost),c.damage,c.block,target,variant);
    r.term(2,5200+z,name(&c.card_type),count as f32/4.);
    if kept{r.term(2,5300+z,target,count as f32)}
}
pub fn batch(pool:&mut Share,s:&State,kind:&str,source:&str,target:i32,due:i32)->(f64,f64){
    let mut b=board(s);assert!(b.terminal.is_none());
    let m=memory(s,due);
    let expected=if pool.on(CHECK){Some(native_facts(&json!(&b),&m,kind,source,target))}else{None};
    let hand=std::mem::take(&mut b.hand);let bag=std::mem::take(&mut b.bag);
    let rest=[std::mem::take(&mut b.discard),std::mem::take(&mut b.exhaust),std::mem::take(&mut b.play),std::mem::take(&mut b.top),std::mem::take(&mut b.bottom)];
    let mut r=typed_facts(&json!(b),&m,kind,source,target,pool,&hand,&bag,&rest);
    if let Some(e)=expected{
        assert!(e.rows==r.rows&&e.flags==r.flags&&e.holes==r.holes&&e.defs==r.defs,"card encodings differ");
        pool.n[16]+=1;
    }
    let (paid,risk)=NET.get().unwrap().predict(&r,true,false);
    assert!(paid.is_finite()&&risk.is_finite());(paid as f64,risk as f64)
}
