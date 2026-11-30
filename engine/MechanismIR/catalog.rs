use serde_json::{json, Value};
use std::{collections::BTreeMap, fs, path::PathBuf};
use sts2_content::cards::{
    dispatch,
    pool_order::{self, Pool},
    spec_index, v0111,
};
use sts2_core::{cards::CardId, potions::CharacterId, GameVersion};

fn main() {
    let out = PathBuf::from(std::env::args().nth(2).unwrap());
    let ver = GameVersion::V0_113_0;
    dispatch::install_default_registry();
    let mut rows = BTreeMap::new();
    let pools = [
        Pool::Colorless,
        Pool::Character(CharacterId::Ironclad),
        Pool::Character(CharacterId::Silent),
        Pool::Character(CharacterId::Defect),
        Pool::Character(CharacterId::Regent),
        Pool::Character(CharacterId::Necrobinder),
        Pool::Character(CharacterId::Fool),
    ];
    let pools: Vec<_> = pools
        .iter()
        .map(|&p| {
            (
                format!("{p:?}"),
                pool_order::generate_all_cards(p, ver),
                pool_order::combat_pool(p, ver, false),
            )
        })
        .collect();
    let active = CardId::all_for(ver);
    let universe: std::collections::BTreeSet<_> = GameVersion::ALL
        .into_iter()
        .flat_map(CardId::all_for)
        .collect();
    for id in universe {
        let forms:Vec<Value>=[false,true].iter().map(|&up| {
            v0111::card_pod_for(id,false,ver).and_then(|mut c| {
                if up && !c.upgrade_for(ver) {return None;} Some(c)
            }).map(|c| json!({
                "cost":c.cost.base(), "damage":c.base_damage, "block":c.base_block,
                "playable_keyword_gate":!sts2_core::card_effects::card_unplayable_inst(&c),"exhausts":sts2_core::card_effects::card_exhausts_inst(&c),"ethereal":sts2_core::card_effects::card_ethereal_inst(&c),"max_upgrade":c.max_upgrade_level(),"can_upgrade":c.is_upgradable(),"effective_keyword_bits":format!("{:?}",c.keyword_override.unwrap_or_else(||sts2_core::card_effects::registry_keyword_override(id))),"upgraded":c.upgraded,"type":format!("{:?}",c.card_type),"target":format!("{:?}",c.target_type),
                "keyword_override":format!("{:?}",c.keyword_override),"tags":format!("{:?}",c.tags)
            })).unwrap_or(Value::Null)
        }).collect();
        let pool: Vec<_> = pools
            .iter()
            .filter(|p| p.1.contains(&id))
            .map(|p| &p.0)
            .collect();
        let solo: Vec<_> = pools
            .iter()
            .filter(|p| p.2.iter().any(|s| s.id == id))
            .map(|p| &p.0)
            .collect();
        let spec = spec_index::spec_for_card_id(id).map(|s| v0111::spec_for(s, ver));
        let name = format!("{id:?}");
        let reach = if matches!(
            id,
            CardId::StrikeIronclad | CardId::DefendIronclad | CardId::Bash | CardId::AscendersBane
        ) {
            "confirmed_starter"
        } else if active.contains(&id) && !spec_index::is_multiplayer_only(id) && !pool.is_empty() {
            "possible"
        } else {
            "undetermined"
        };
        rows.insert(name,json!({"active":active.contains(&id),"registered":sts2_core::card_effects::lookup(id).is_some(),
            "versions":GameVersion::ALL.iter().filter(|&&v|CardId::all_for(v).contains(&id)).map(|v|format!("{v:?}")).collect::<Vec<_>>(),
            "forms":forms,"keywords":spec.map(|s|s.keywords.0),"rarity":spec.map(|s|format!("{:?}",s.rarity)),
            "pools":pool,"solo_combat_pools":solo,"generation_gate":v0111::can_be_generated_in_combat(id,ver),
            "multi_only":spec_index::is_multiplayer_only(id),"reach":reach}));
    }
    fs::write(
        out.join("catalog.json"),
        serde_json::to_vec_pretty(
            &json!({"schema":"rep/0.1","rules":spire_engine::RULES,"cards":rows}),
        )
        .unwrap(),
    )
    .unwrap();
}
