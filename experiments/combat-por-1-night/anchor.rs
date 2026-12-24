//! One feedback point, after the reference and an initial native sample of siblings.
//! The frontier order changes, the set of legal actions does not.
use super::*;
use std::collections::VecDeque;
thread_local! {static PRICE:Cell<i32>=const{Cell::new(0)};}
pub(super) fn clear(){PRICE.with(|a|a.set(0));}
pub(super) fn price()->i32{PRICE.with(|a|a.get())}
pub(in super::super) fn redirect(root:&Driver,v:View,menu:&OpenMenu,front:&mut VecDeque<Frontier>,cap:usize)->bool{
    let c=cfg();
    if c.anchor==0||front.is_empty()||menu.transitions<14||menu.transitions+12>=cap{return false}
    if c.anchor>=4 && (menu.transitions<24 || front.len()<12){return false}
    let mut elite:Vec<(Vec<usize>,i32)>=Vec::new();
    let mut ids=Vec::new();
    for(i,x)in menu.choices.iter().enumerate(){
        if x["end"]["terminal"]==true {continue}
        ids.push(i);if ids.len()==10{break}
    }
    if ids.len()<3{return false}
    let t=Instant::now();
    let mut price=6;
    if matches!(c.anchor,2|3|4){
        let rows=ids.iter().map(|&i|{
            let mut x=menu.choices[i].clone();menu.card_table.expand(&mut x["end"]);x
        }).collect::<Vec<_>>();
        let step=COST.with_borrow(|m|m.start[0]);
        let room=root.environment().encounter().map_or("Unknown",|x|x.1);
        let reply=request(json!({"por_anchor":rows,"version":c.anchor,"step":step,"transitions":menu.transitions,"ids":ids,
              "deck":v.run.deck,"act":v.run.act,"room":room})); 
        if c.anchor==4{
            price=reply["price"].as_i64().unwrap()as i32;
            let support:Vec<i32>=serde_json::from_value(reply["extra"].clone()).unwrap();
            assert_eq!(support.len(),ids.len());
            for (i,weight)in ids.iter().zip(support){
                assert!((0..=100).contains(&weight));
                if weight>0{
                    let path=serde_json::from_value(menu.choices[*i]["actions"].clone()).unwrap();
                    elite.push((path,weight));
                }
            }
        }else{price=reply.as_i64().unwrap()as i32;}
        assert!((2..=20).contains(&price));
    }
    PRICE.with(|p|p.set(price));
    cost(4,t);
    let t=Instant::now();
    if c.anchor!=3 {
        // Stable, no sleep set and no deletion. Keep untried first actions at the front.
        let z=front.make_contiguous();
        z.sort_by_cached_key(|node|{
            let v=node.parent.1.view();
            let score=elite.iter().map(|(p,w)|{
                let l=p.iter().zip(&node.path).take_while(|(a,b)|a==b).count().min(3);
                *w*l as i32
            }).max().unwrap_or(0);
            let w=combo::advantage(v,node.next,price)+score;
            (i32::from(!node.path.is_empty()),-w)
        });
    }
    cost(5,t);
    true
}
