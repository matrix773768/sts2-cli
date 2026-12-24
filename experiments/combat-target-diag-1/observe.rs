//! Read-only native binding, identity and effect trace at physical decisions.
use super::*;
pub(super) fn start(){
 sts2_core::TG_MEASURE.with_borrow_mut(|x|{assert!(x.is_none());*x=Some(Vec::new())});
}
pub(super) fn stop()->Value{
 json!(sts2_core::TG_MEASURE.with_borrow_mut(|x|x.take().expect("unarmed")))
}
pub(super) fn actual(d:&Driver,v:View,step:usize,act:usize)->Value{
 let evt=classify_chance(d,act);
 let ids=d.environment().tg_ids();
 let b=v.combat.unwrap();
 assert_eq!(ids.0.len(),b.hand.len());assert_eq!(ids.1.len(),b.enemies.len());
 json!({"step":step,"b":b,"menu":v.menu.iter().map(|a|format!("{a:?}")).collect::<Vec<_>>(),
        "ix":act,"mask":v.masked,"ids":ids,"event":evt,"ai":d.environment().diagnostic_ai()})
}
pub(super) fn replay(mut d:Driver,tape:&[Value],job:&Value)->Value{
 let low=job["at"].as_u64().unwrap_or(0)as usize;let mut f=d.observe();let mut rows=vec![];
 let mut entries=vec![];let mut fresh=true;let only=job["only"]==true;
 for (j,a) in tape.iter().enumerate(){
    let i=a.as_u64().unwrap()as usize;
    let l=(0..f.view().menu.len()).find(|&n|f.native_index(n)==Some(i)).expect("tape");
    let combat=f.view().combat.is_some();
    let rec=combat&&j>=low&&!only;
    if combat && fresh {
      let v=f.view();let b=v.combat.unwrap();
      entries.push(json!([j,d.environment().encounter(),b.hp,b.enemies.iter().filter(|e|e.hp>0).count(),v.run.act,b.enemies.iter().map(|e|&e.kind).collect::<Vec<_>>()]));
    }
    if rec{rows.push(actual(&d,f.view(),j-low,i));start()}
    fresh=!combat;
    f=d.step(&f,l).expect("native tape");
    if rec{let last=rows.last_mut().unwrap();last["effects"]=stop();last["after"]=json!(f.view().run.hp);}
 }
 json!({"world":job["seed"],"search_log":[],"trace":rows,"snap":entries,"steps":tape.len()})
}
