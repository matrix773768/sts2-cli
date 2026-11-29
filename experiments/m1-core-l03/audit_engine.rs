//! Test-only oracle. No physical state reference is accepted by World::opening.
use crate::{environment::Environment,inference::{Lightweight,Model},natural::World,public::board};
use serde_json::json;
#[test]
fn paired_natural_c_and_hidden_perturbation(){
    let mut roots=0;
    let mut exact=0;
    let mut edges=0;
    for seed in 954100..954420 {
        let mut env=Environment::new(seed);
        for _ in 0..40 {
            let o=env.observe();
            if let Some(b)=&o.combat{
                let Ok(w)=World::opening(b,&o.run) else{break};
                let true_state=env.rm.combat.as_ref().unwrap();
                let mut changed=true_state.clone();
                changed.player.draw.reverse(); // admitted fresh roots have no pins
                changed.run_rng=sts2_core::run_rng_set::RunRngSet::new_for(changed.game_version,12345);
                changed.rng=sts2_core::dotnet_rng::Rng::from_search_seed(989);
                let alt=board(&changed);
                assert_eq!(b,&alt);
                let second=World::opening(&alt,&o.run).unwrap();
                let a=w.sample(17);let z=second.sample(17);
                assert_eq!(a.packet(&o.run),z.packet(&o.run));
                for k in a.packet(&o.run)["bindings"].as_array().unwrap() {
                    if k[0]!="end" && k[0]!="play"{continue;}
                    assert_eq!(a.step(k).unwrap().packet(&o.run),z.step(k).unwrap().packet(&o.run));
                    edges+=1;
                }
                if w.exact{
                    let mut oracle=true_state.clone();
                    let (_,c)=sts2_core::combat_loop::engine_step(&mut oracle,sts2_core::Action::EndTurn);
                    let leaf=a.step(&json!(["end"])).unwrap().packet(&o.run);
                    assert_eq!(json!(board(&oracle)),leaf["board"]);
                    assert_eq!(json!(c),leaf["boundary"]);
                    exact+=1;
                }
                roots+=1;break;
            }else{
                let Some(i)=Lightweight.batch(&[&o])[0].best() else{break};
                if env.step(&o,i).is_err(){break;}
            }
        }
        if roots>=32 && exact>=8{break;}
    }
    assert!(roots>=32 && exact>=8);
    println!("public roots {roots}, same public edges {edges}, real C matches {exact}");
}
