"""Add synchronous public control to the frozen L0.1 synthetic battle harness."""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
src=Path(sys.argv[1])/"spire-engine/src"
p=src/"lib.rs"
text=p.read_text()
if "pub fn l01_board" not in text:
    with p.open("a") as out:out.write("""
pub fn l01_board(s: &sts2_core::CombatState) -> public::Board { public::board(s) }
pub fn l01_run(r: &sts2_core::run_manager::RunManager) -> public::RunFacts { public::RunFacts::from_run(r) }
pub fn panel_input(b:public::Board,a:Vec<sts2_core::Action>,r:&public::RunFacts)->environment::Observation{
    search_input::input(b,a,&[],Some(r)).unwrap()
}
""")
s=(here.parent/"m1-core-l01/synthetic.rs").read_text()
anchor="    let status = loop {"
s=s.replace(anchor,"""    use std::io::Write;
    use spire_engine::inference::{Lightweight,Model};
    use spire_engine::natural::{World,bind};
    let arm=std::env::var("L03_PANEL_ARM").unwrap();
    let mut posterior=World::opening(&opening,&run);
    let mut previous=Value::Null;
"""+anchor)
anchor="        if trace {"
s=s.replace(anchor,"""        let ix=if arm=="l0"{ix}else{
            if count>0 && arm=="v2" {posterior=posterior.and_then(|w|w.condition(&previous,&board));}
            let bindings=legal.iter().map(|a|{let k=bind(a);if k.is_null(){json!(["other"])}else{k}}).collect::<Vec<_>>();
            let suggested=Lightweight.batch(&[&spire_engine::panel_input(board.clone(),legal.to_vec(),&run)])[0].best();
            let frame=json!({"board":board,"state":{"deck":run.deck.iter().map(|c|(&c.kind,c.level,&c.enchantments,&c.affliction)).collect::<Vec<_>>()},"opening":count==0,"support":posterior.as_ref().map(|w|w.exact).map_err(|s|*s),"bindings":bindings,"suggested":suggested,"step":count});
            println!("{}",frame);
            std::io::stdout().flush().unwrap();
            let mut nodes:Vec<World>=vec![];
            loop{
                let mut line=String::new();
                assert!(std::io::stdin().read_line(&mut line).unwrap()>0);
                if let Ok(i)=line.trim().parse::<usize>() {previous=bindings[i].clone();break i;}
                let q:Value=serde_json::from_str(&line).unwrap();
                let n=if let Some(seed)=q["seed"].as_u64(){posterior.as_ref().map(|p|p.sample(seed)).map_err(|s|*s)}
                    else{nodes.get(q["parent"].as_u64().unwrap() as usize).ok_or("parent").and_then(|p|p.step(&q["action"]))};
                let answer=n.map(|p|{let mut f=p.packet(&run);f["node"]=json!(nodes.len());nodes.push(p);f});
                println!("{}",json!(answer));std::io::stdout().flush().unwrap();
            }
        };
"""+anchor)
(src/"bin/panel03.rs").write_text(s)

