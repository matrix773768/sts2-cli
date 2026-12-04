use super::{BTreeMap, BTreeSet, Card, Enemy, Hypothesis, Played};

#[derive(serde::Deserialize)]
pub(super) struct Scores {
    use_score: Vec<f32>,
    joint: Vec<Vec<f32>>,
    target: Vec<Vec<f32>>,
    order: Vec<Vec<f32>>,
    set_key: Vec<Vec<f32>>,
    enemy_key: Vec<Vec<f32>>,
    previous_query: Vec<Vec<f32>>,
    previous_card: Vec<Vec<f32>>,
    previous_enemy: Vec<Vec<f32>>,
}

pub(super) struct Actor {
    scores: Scores,
    pub(super) hand: Vec<Card>,
    enemies: Vec<Enemy>,
    slots: BTreeMap<Card, usize>,
    enemy_slots: BTreeMap<Enemy, usize>,
    set_dot: Vec<Vec<f32>>,
}

fn dot(a: &[f32], b: &[f32]) -> f32 {
    a.iter().zip(b).map(|(x, y)| x * y).sum()
}

impl Actor {
    pub(super) fn new(scores: Scores, hand: Vec<Card>, enemies: Vec<Enemy>) -> Self {
        assert_eq!(scores.use_score.len(), hand.len());
        assert_eq!(scores.enemy_key.len(), enemies.len());
        let slots = hand.iter().enumerate().map(|(i, &card)| (card, i)).collect();
        let enemy_slots = enemies.iter().enumerate().map(|(i, &enemy)| (enemy, i)).collect();
        let set_dot = scores.set_key.iter().map(|row| {
            scores.enemy_key.iter().map(|key| 0.2 * dot(row, key)).collect()
        }).collect();
        Self { scores, hand, enemies, slots, enemy_slots, set_dot }
    }

    pub(super) fn known(&self, card: Card) -> bool {
        self.slots.contains_key(&card)
    }

    pub(super) fn known_enemy(&self, foe: Enemy) -> bool {
        self.enemy_slots.contains_key(&foe)
    }

    pub(super) fn margin(&self, a: Card, b: Card) -> f32 {
        match (self.slots.get(&a), self.slots.get(&b)) {
            (Some(&i), Some(&j)) => self.scores.order[i][j],
            _ => 0.0,
        }
    }

    fn use_margin(&self, slot: usize, signs: &[f32]) -> f32 {
        let adjustment: f32 = signs.iter().zip(&self.scores.joint[slot]).map(|(a, b)| a * b).sum();
        self.scores.use_score[slot] + adjustment / (slot.max(1) as f32).sqrt()
    }

    pub(super) fn root_sets(&self, width: usize) -> Vec<BTreeSet<Card>> {
        let mut beam = vec![(Vec::new(), 0.0_f32)];
        for (slot, _) in self.hand.iter().enumerate() {
            let mut expanded = Vec::new();
            for (mut signs, score) in beam {
                let use_margin = self.use_margin(slot, &signs);
                // Sum both choices in the same use head. Softplus is stable for large logits.
                let normalize = use_margin.max(0.0) + (-use_margin.abs()).exp().ln_1p();
                signs.push(-1.0);
                expanded.push((signs.clone(), score - normalize));
                *signs.last_mut().unwrap() = 1.0;
                expanded.push((signs, score + use_margin - normalize));
            }
            expanded.sort_by(|a, b| b.1.total_cmp(&a.1));
            expanded.truncate(width);
            beam = expanded;
        }
        beam.into_iter().map(|(signs, _)| {
            self.hand.iter().zip(signs).filter_map(|(&card, sign)| (sign > 0.0).then_some(card)).collect()
        }).collect()
    }

    pub(super) fn complete(&self, hand: &[Card], ready: &BTreeSet<Card>, played: &[Played],
                           h: &Hypothesis, constrain_ready: bool) -> (BTreeSet<Card>, BTreeMap<Card, f32>) {
        let present: BTreeSet<_> = hand.iter().copied().collect();
        let mut signs = Vec::with_capacity(self.hand.len());
        let mut chosen = BTreeSet::new();
        let mut margins = BTreeMap::new();
        for (slot, &card) in self.hand.iter().enumerate() {
            let margin = self.use_margin(slot, &signs);
            let used = played.iter().any(|p| p.card == card);
            let sign = if used {
                1.0
            } else if !present.contains(&card) {
                0.0 // An instance which left the hand unplayed is no longer an open variable.
            } else if let Some(required) = h.usage(card) {
                if required { 1.0 } else { -1.0 }
            } else if constrain_ready && !ready.contains(&card) {
                // Deferred for this completion. A later native resource change can restore it.
                0.0
            } else if margin >= 0.0 {
                1.0
            } else {
                -1.0
            };
            signs.push(sign);
            if present.contains(&card) && !used {
                margins.insert(card, margin);
                if sign > 0.0 { chosen.insert(card); }
            }
        }
        for &card in hand {
            if self.known(card) || played.iter().any(|p| p.card == card) { continue; }
            margins.insert(card, 0.0);
            if h.usage(card) == Some(true) { chosen.insert(card); }
        }
        (chosen, margins)
    }

    pub(super) fn target_score(&self, card: Card, enemy: Option<Enemy>, members: &BTreeSet<Card>, played: &[Played]) -> f32 {
        let (Some(&i), Some(&j)) = (self.slots.get(&card), enemy.and_then(|e| self.enemy_slots.get(&e))) else { return 0.0; };
        let query = &self.scores.previous_query[i];
        let context: f32 = members.iter().filter_map(|id| self.slots.get(id)).map(|&slot| self.set_dot[slot][j]).sum();
        let occupancy = dot(query, &self.scores.previous_enemy[j]);
        let pressure: f32 = played.iter().filter(|p| p.target == enemy).map(|p| {
            self.slots.get(&p.card).map_or(0.0, |&slot| dot(query, &self.scores.previous_card[slot]) + occupancy)
        }).sum();
        self.scores.target[i][j] + context / members.len().max(1) as f32 + 0.23 * pressure
    }

    pub(super) fn order_priority(&self, card: Card, members: &BTreeSet<Card>) -> f32 {
        members.iter().map(|&other| self.margin(card, other)).sum()
    }

    pub(super) fn enemy_order(&self, a: Option<Enemy>, b: Option<Enemy>) -> std::cmp::Ordering {
        let rank = |target: Option<Enemy>| target.and_then(|id| self.enemies.iter().position(|&x| x == id)).unwrap_or(usize::MAX);
        rank(a).cmp(&rank(b))
    }
}
