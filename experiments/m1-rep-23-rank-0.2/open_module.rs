
// The offline sampler receives native opening observations but never computes an outcome.
pub fn rank02_open_batch(seed: u32, template: &Value, blocks: &[Value])
    -> Result<Value, &'static str> {
    let start = std::time::Instant::now();
    if template["terminal"] != Value::Null || template["hp"] != "full" {
        return Err("rank02_only_starts_full_queries");
    }
    let requested_act = if template["act2_standard"] == true { 2 } else { 1 };
    let source = template["prefix"].as_array().ok_or("source_prefix")?;
    let (driver, frame) = replay(Driver::new(seed), source)?;
    let recovered = start.elapsed().as_nanos();
    let mut q = template.clone();
    let mut rows = Vec::new();
    for block in blocks {
        q["enc"] = block["enc"].clone();
        let mut slots = Vec::new();
        for key in block["keys"].as_array().ok_or("rank02_keys")? {
            q["key"] = key.clone();
            let (opened, _, receipt) = enter(&driver, &frame, &q, &[], requested_act)?;
            let c = opened.environment().rm.combat.as_ref().ok_or("rank02_no_combat")?;
            let link = c.deck_link.ok_or("rank02_no_deck_link")?;
            let map = |ids: &[sts2_core::CardUid]| -> Vec<Option<usize>> {
                ids.iter().map(|&uid| link.deck_index_of(uid)).collect()
            };
            let hand = map(&c.player.hand);
            let draw = map(&c.player.draw); // Materialized native draws pop the front.
            slots.push(json!({"hand":hand,"draw":draw,"discard":map(&c.player.discard),
                "exhaust":map(&c.player.exhaust),"initial":receipt["initial"]["board"]["hand"],
                "rng":c.run_rng.combat_counter_fingerprint()}));
        }
        rows.push(slots);
    }
    Ok(json!({"rows":rows,"recover_ns":recovered,"total_ns":start.elapsed().as_nanos()}))
}
