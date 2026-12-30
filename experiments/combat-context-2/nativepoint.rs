// Read only the visible menu at the current decision. No ticket, future hand,
// hidden enemy state, terminal payoff or arm identifier enters the selector.
#[derive(Default)]
struct PilotRecord{
    hits:[usize;3],seen:usize,eligible:usize,examples:Vec<Value>
}
#[derive(Default)]
struct Trigger{
    kind:usize, locked:bool, triggered:usize, example:Value
}
fn opportunity(v:View, priority:&[usize])->Option<(usize,usize)>{
    let b=v.combat?;
    let first=*priority.first()?;
    let threat:i32=b.enemies.iter().filter(|e|e.hp>0).filter_map(|e|e.attack).map(|(d,n)|d.max(0)*n as i32).sum();
    let gap=threat-b.block;
    let hp:i32=b.enemies.iter().filter(|e|e.hp>0).map(|e|e.hp+e.block).sum();
    let danger=gap>=b.hp;
    let mut block=None;let mut finisher=None;let mut attack=None;
    let mut base_block=false;let mut can_kill=false;let mut base_attack=false;
    for &i in priority{
        if let PlayCard{hand_idx,target}=v.menu[i]{
            let c=&b.hand[hand_idx];
            let kill=target.is_some_and(|j|{
                let e=&b.enemies[j as usize];
                e.hp>0&&c.damage>=e.hp+e.block
            });
            if i==first{
                base_block=c.block>0;can_kill=kill;base_attack=c.damage>0;
            }else{
                if kill&&finisher.is_none(){finisher=Some(i)}
                if c.block>0&&block.is_none(){block=Some(i)}
                if c.damage>0&&attack.is_none(){attack=Some(i)}
            }
        }
    }
    if !can_kill{
        if let Some(q)=finisher{return Some((0,q))}
        if !base_block&&gap>=5&&(danger||b.energy<=1)&&hp>12{
            if let Some(q)=block{return Some((1,q))}
        }
    }
    if !base_attack&&gap<=2&&base_block{
        if let Some(q)=attack{return Some((2,q))}
    }
    None
}
fn intervene(v:View, priority:&[usize], path:&[usize], log:&mut PilotRecord, live:&mut Trigger,
             fired:&mut bool, seen:&mut [bool;3], mode:usize)->Option<usize>{
    let base=*priority.first()?;
    if mode==0||*fired{return Some(base)}
    if !live.locked{log.seen+=1;}
    if let Some((kind,alternative))=opportunity(v,priority){
        let snapshot=||{
            let b=v.combat.unwrap();
            json!({"hp":b.hp,"block":b.block,"energy":b.energy,"turn":b.turn,"path":path,
                "kind":kind,"base":base,"alternative":alternative,
                "a":format!("{:?}",v.menu[base]),"b":format!("{:?}",v.menu[alternative]),
                "hand":b.hand.iter().map(|c|(&c.kind,c.cost,c.level)).collect::<Vec<_>>()})
        };
        if !live.locked{
            log.eligible+=1;
            if !seen[kind]{
                log.hits[kind]+=1;seen[kind]=true;
                if log.examples.len()<2{log.examples.push(snapshot())}
            }
        }else if live.kind==kind+1{
            *fired=true;
            live.triggered+=1;
            if live.example.is_null(){live.example=snapshot()}
            return Some(alternative)
        }
    }
    Some(base)
}
fn nominate(a:&PilotRecord,b:&PilotRecord,mode:usize)->usize{
    if mode==0{return 0}
    if mode==3{return 2} // same simple defensive rule, independent of context
    let mut max=1;let mut selected=0;
    for t in 0..3{
        let bias=a.hits[t].abs_diff(b.hits[t]);
        if bias>max{max=bias;selected=t+1}
    }
    selected
}
