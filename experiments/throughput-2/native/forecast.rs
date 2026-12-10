// Included in battle_local. All fields used by intent_features are public.
struct ForecastEntry {
    kind: String,
    intents: Vec<String>,
    move_name: Option<String>,
    thorns: bool,
    tokens: Vec<(u16, f32)>,
}

#[derive(Default)]
pub struct ForecastScratch {
    intents: Vec<ForecastEntry>,
    ids: Vec<u16>,
    weights: Vec<f32>,
}

impl ForecastScratch {
    pub fn encode(&mut self, s: &Sample, p: &mut Packed, v: View) {
        use spire_engine::perf21_clock as perf;
        let board = v.combat.unwrap();
        std::mem::swap(&mut p.ids, &mut self.ids);
        std::mem::swap(&mut p.weights, &mut self.weights);
        p.ids.clear();
        p.weights.clear();
        let mut start = 0;
        for (row, end) in p.ends.iter_mut().enumerate() {
            let next = *end as usize;
            p.ids.extend_from_slice(&self.ids[start..next]);
            p.weights.extend_from_slice(&self.weights[start..next]);
            start = next;
            if let Some(entity) = s.entities.get(row).filter(|e| e.kind == K::Enemy as i32) {
                let enemy = &board.enemies[entity.position as usize];
                if enemy.hp > 0 {
                    let thorns = enemy.powers.iter().any(|(power, amount)| power == "Thorns" && *amount > 0);
                    let index = self.intents.iter().position(|entry| entry.kind == enemy.kind
                        && entry.intents == enemy.visible_intents && entry.move_name == enemy.intent
                        && entry.thorns == thorns);
                    let at = if let Some(index) = index {
                        perf::count("tp2_intent_hits", 1);
                        index
                    } else {
                        perf::count("tp2_intent_misses", 1);
                        let mut tokens = intent_features(enemy, true).unwrap_or_else(|| vec![(6899, 1.)]);
                        if let Some(now) = intent_features(enemy, false) {
                            tokens.extend(now.into_iter().map(|(id, value)| (id+20, value)));
                        }
                        if self.intents.len() == 12 { self.intents.remove(0); }
                        self.intents.push(ForecastEntry {kind:enemy.kind.clone(), intents:enemy.visible_intents.clone(),
                                                       move_name:enemy.intent.clone(), thorns, tokens});
                        self.intents.len()-1
                    };
                    for &(id, value) in &self.intents[at].tokens {
                        p.ids.push(id);
                        p.weights.push(value);
                    }
                }
            }
            *end = p.ids.len() as u32;
        }
    }
}
