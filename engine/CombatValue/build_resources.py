"""Replay the raw physical tape independent of all networks and collect permanent-resource changes."""

from build_search import compile_engine
from build import *


def main():
    dest = BUILD
    engine = dest / "engine"
    path = engine / "src/bin/rep4a1.rs"
    (path.parent / "resource_main.rs").write_text(
        replace(path.read_text(), "mod collect;", '#[path="resource_collect.rs"] mod collect;')
    )
    path = engine / "src/bin/collect.rs"
    s = path.read_text()
    marker = "    let mut report = vec![];"
    s = replace(
        s,
        marker,
        """    if jobs[0]["restore_resources"]==true{
        let mut rows=vec![];
        for j in jobs.as_array().unwrap(){
            let mut d=Driver::new(j["seed"].as_u64().unwrap() as u32);
            let mut frame=d.observe();let mut ledger=Ledger::default();
            let mut events=vec![];let mut fights=vec![];let mut c_check=vec![];let mut draw_check=vec![];
            let mut last=resources_at(frame.view(),&mut ledger);
            events.push(json!([0,last]));
            for (step,action) in j["physical"].as_array().unwrap().iter().enumerate(){
                let native=action.as_u64().unwrap() as usize;
                let v=frame.view();let enc=d.environment().encounter();let combat=v.combat.is_some();
                let local=(0..v.menu.len()).find(|&i|frame.native_index(i)==Some(native)).expect("replay legality");
                if combat {sts2_core::combat_loop::REP9B_PRE_DRAW.with(|tap|tap.set(Some(resource_boundary)));}
                let next=d.step(&frame,local).expect("executed tape step");
                sts2_core::combat_loop::REP9B_PRE_DRAW.with(|tap|tap.set(None));
                BOUNDARIES.with(|buf|for data in buf.borrow_mut().drain(..){
                    if data[0]==-12 {c_check.push(json!([step,data[1]]));}
                    else{draw_check.push(json!([step,data[0]]));}
                });
                if combat && (next.view().combat.is_none() || d.environment().encounter()!=enc || d.environment().outcome().is_some()){
                    let death=d.environment().outcome()==Some(Outcome::Death);
                    fights.push(json!([step,if death{0}else{hp(next.view())},!death]));
                }
                let now=resources_at(next.view(),&mut ledger);
                if now!=last {events.push(json!([step+1,now]));last=now;}
                frame=next;
            }
            rows.push(json!({"world":j["seed"],"settled":fights,"cs":c_check,"draws":draw_check,"events":events,"cards":ledger.cards}));
        }
        fs::write(work.join("episodes.json"),serde_json::to_vec(&rows).unwrap()).unwrap();return
    }
"""
        + marker,
    )
    s += """
fn resources_at(v:View,l:&mut Ledger)->Value{
    json!({"deck":v.run.deck.iter().map(|c|l.card(c)).collect::<Vec<_>>(),"gold":v.run.gold,"max":maxhp(v),"relics":v.run.relics,"potions":v.run.potions,"slots":v.run.potion_slots,"capacity":v.run.belt_capacity})
}
fn resource_boundary(s:&sts2_core::CombatState,marker:i32,_:bool){
    if marker== -12 || marker>=0 {BOUNDARIES.with(|b|b.borrow_mut().push(json!([marker,s.player.current_hp])));}
}
"""
    (path.parent / "resource_collect.rs").write_text(s)
    path = engine / "Cargo.toml"
    config = path.read_text()
    if 'name="rep12a_resources"' not in config:
        path.write_text(
            config
            + '\n[[bin]]\nname="rep12a_resources"\npath="src/bin/resource_main.rs"\nrequired-features=["rep3-probe"]\n'
        )
    compile_engine(dest, "rep12a_resources")


if __name__ == "__main__":
    main()
