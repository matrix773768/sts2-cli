use serde_json::{Value,json};
use sts2_core::cards::{CardId,card_model_entry};
use sts2_core::GameVersion;
fn main() {
    use CardId::*;
    let version=GameVersion::V0_113_0;
    let mut rules=json!({});
    for (id,ops,var,magic) in [
        (ChargeBattery,vec!["GainBlock","ApplyPowerSelf"],"Energy",[1,1]),
        (Hologram,vec!["GainBlock","ReturnFromDiscard"],"Return",[1,1]),
        (Injury,vec![],"",[0,0]),(SpoilsMap,vec![],"",[0,0]),
        (NeowsFury,vec!["Attack","ReturnFromDiscard"],"Return",[2,3]),
        (PrepTime,vec!["ApplyPowerSelf"],"PrepTime",[4,6]),
        (SweepingBeam,vec!["AttackAll","Draw"],"Cards",[1,1])
    ] {
        let mut row=json!({"OrderedVarNames":if var==""{vec![]}else{vec![var]},"operations":ops.iter().map(|op|json!({"Op":op})).collect::<Vec<_>>()});
        for (up,p) in [(false,"Base"),(true,"Upgraded")] {
            let c=sts2_content::cards::v0111::card_pod_for(id,up,version).unwrap();
            row["Type"]=json!(format!("{:?}",c.card_type));
            row["Target"]=json!(format!("{:?}",c.target_type).trim_end_matches('_'));
            row[format!("{p}Cost")]=json!(c.cost.base());
            row[format!("{p}Damage")]=json!(c.base_damage);
            row[format!("{p}Block")]=json!(c.base_block);
            row[format!("{p}Hits")]=json!(usize::from(c.base_damage>0));
            row[format!("{p}Magic")]=json!(magic[usize::from(up)]);
            row[format!("{p}VarValues")]=if var==""{json!([])}else{json!([magic[usize::from(up)]])};
        }
        rules[card_model_entry(id)]=Value::from(row);
    }
    println!("{}",serde_json::to_string_pretty(&rules).unwrap());
}
