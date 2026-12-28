"""Full Cartesian reveal and a deliberately restricted post-reveal menu."""
from build1 import replace as patch
def engine(files,local):
    v=files['generation.rs']
    k='    if pair_domain(s){return pair_view(g,s).map(Some)}'
    v=patch(v,k,'    if s.x[ROOM]==197&&s.x[378]!=0{return acid_view(g,s).map(Some)}\n'+k)
    k='        DISTRACT=>Some(27),'
    v=patch(v,k,k+'\n        ACID=>Some(ACID_COUNT),')
    k='    if den==27 {'
    v=patch(v,k,'    if den==ACID_COUNT{return acid_receive(g,s,ticket)}\n'+k)
    files['generation.rs']=v+'\n'+local('acid')
    k='    if c.kind==SHELVED{return true}'
    files['listeners.rs']=patch(files['listeners.rs'],k,'    if acid_lock(s,c){return true}\n'+k)
    v=patch(files['items.rs'],'30..=52);','30..=53);')
    k='        POWER_POTION => {'
    v=patch(v,k,'        53=>{s.x[FORK]=215;z.draw=1}\n'+k)
    files['items.rs']=patch(v,'} else if s.x[POT] != FAIRY {','} else if s.x[POT] != FAIRY && (s.x[POT]!=53 || size(s.h)<=7 && s.x[RAMP]==0) {')
    k='&& (a == 83 || !matches!(s.x[POT],'
    v=patch(files['menu.rs'],k,'&& (s.x[POT]!=53 || a==83 || size(s.h)<=7 && s.x[RAMP]==0)\n                    '+k)
    k='&& g.cards[s.x[CHEAP] as usize - 1].target == 1'
    files['menu.rs']=patch(v,k,k+'\n                    && !acid_lock(s,g.cards[s.x[CHEAP] as usize - 1])')
def host(v):
    k='        let mut at=0u32;let mut guard=0u32;let mut open=0u32;'
    v=patch(v,k,"""        if s.x[377]==197 && s.x[378]!=0{
            let x=&s.x;
            // Only when all 3 grants are fresh. Later draws may have
            // different visible hands, requiring distinct quotes.
            if x[24]==0 && x[142]!=0 && (x[38]!=0||x[378]==33) && (x[141]!=0||x[379]==7){
                let a=x[378]as u32;
                let b=match x[379]{3|8|11|13|16|23|25=>1,2|4|14|18=>2,_=>0};
                let c=match x[380]{3|7|16=>1,4|6|10|13|14=>2,_=>0};
                let j=x[38].max(1)as usize-1;
                let mut h=s.h;
                if x[38]>0{h-=one(j)}
                if x[141]>0{h-=one(x[141]as usize-1)}
                h-=one(x[142]as usize-1);
                return [a,b,c,(h^(h>>64))as u32,((h>>32)^(h>>96))as u32,197]
            }
            return [0,0,0,0,id as u32,197]
        }
"""+k)
    return patch(v,'if matches!(x[FORK],BLUE_FORK|WHITE_FORK){5800}', 'if x[377]==197&&x[FORK]==215{10600}else if matches!(x[FORK],BLUE_FORK|WHITE_FORK){5800}')
def driver(s):
    k='    if cmd == "offer" {'
    return patch(s,k,"""    if cmd=="acid"{
        let a=num(&mut x);
        if a!=82||s.x[26]!=53||!m1[..n].contains(&a){return Err("illegal")}
        let ticket:u64=num(&mut x);
        let t=reveal_generation(&game,play(&game,s,a),ticket).map_err(|_| "acid-source")?;
        return Ok(write_state(t))
    }
"""+k)
