//! Exact finite belief for a fully specified migration fixture. The constructor is the domain guard.
//! Each hidden order has equal prior multiplicity. Descendants retain all consistent orders.
use crate::policy::public_board;
use serde_json::{json, Value};
use std::collections::BTreeMap;
use sts2_core::{
    apply, cards::CardId, legal_actions, Action, CardUid, CombatPhase, CombatState, GameVersion,
};

#[derive(Clone)]
pub struct Node {
    worlds: Vec<CombatState>,
    history: Vec<(usize, String)>,
}
pub struct Expansion {
    pub denominator: usize,
    pub unresolved: usize,
    pub children: Vec<(usize, Node)>,
}
fn observable(s: &CombatState) -> String {
    json!([
        public_board(s),
        format!("{:?}", s.player.discard),
        format!("{:?}", s.player.exhaust),
        format!("{:?}", s.pending_choice),
        format!("{:?}", legal_actions(s)),
        s.is_over,
        s.player_won
    ])
    .to_string()
}
pub fn public_root() -> Node {
    sts2_content::cards::dispatch::ensure_installed();
    use CardId::*;
    let mut base = CombatState {
        game_version: GameVersion::V0_113_0,
        phase: CombatPhase::PlayerPlayPhase,
        round: 1,
        ..Default::default()
    };
    base.player.current_hp = 60;
    base.player.max_hp = 80;
    base.player.energy = 3;
    base.player.max_energy = 3;
    base.init_player_creature();
    for _ in 0..2 {
        base.spawn_enemy(sts2_core::MonsterKind::Nibbit);
    }
    for c in &mut base.creatures {
        if c.species.is_some() {
            c.current_hp = 80;
            c.max_hp = 80;
        }
    }
    for (index, (id, upgrade)) in [
        (StrikeIronclad, false),
        (StrikeIronclad, true),
        (DefendIronclad, false),
        (PommelStrike, false),
        (Headbutt, false),
        (StrikeIronclad, false),
        (DefendIronclad, false),
        (DefendIronclad, true),
        (DefendIronclad, false),
        (StrikeIronclad, true),
    ]
    .into_iter()
    .enumerate()
    {
        let mut card =
            sts2_content::cards::v0111::card_pod_for(id, upgrade, base.game_version).unwrap();
        card.uid = CardUid::new(index as u32 + 1).unwrap();
        if index < 5 {
            base.player.hand.push(card.uid);
        } else if index < 8 {
            base.player.draw.push(card.uid);
        } else {
            base.player.discard.push(card.uid);
        }
        base.cards.push(card);
    }
    let mut worlds = Vec::new();
    let ids = base.player.draw.clone();
    for i in 0..3 {
        for j in 0..3 {
            if i != j {
                let mut w = base.clone();
                w.player.draw.clear();
                w.player.draw.extend([ids[i], ids[j], ids[3 - i - j]]);
                worlds.push(w);
            }
        }
    }
    Node {
        worlds,
        history: Vec::new(),
    }
}
impl Node {
    pub fn legal(&self) -> Vec<Action> {
        legal_actions(&self.worlds[0]).into_vec()
    }
    pub fn observe(&self) -> String {
        observable(&self.worlds[0])
    }
    // Structural provenance: conservative identity; no merging distinct histories.
    pub fn semantic_key(&self) -> String {
        json!([
            "infra3a-fixed-ten-v1",
            "0.113.0",
            "pre-draw",
            "no-value-v1",
            self.history
        ])
        .to_string()
    }
    pub fn expand(&self, i: usize) -> Expansion {
        let menu = self.legal();
        let action = &menu[i];
        let denominator = self.worlds.len();
        let mut result = Expansion {
            denominator,
            unresolved: 0,
            children: vec![],
        };
        if !matches!(
            action,
            Action::PlayCard { .. } | Action::ResolveChoice { .. }
        ) {
            result.unresolved = denominator;
            return result;
        }
        let mut groups = BTreeMap::<String, Vec<CombatState>>::new();
        for parent in &self.worlds {
            assert_eq!(legal_actions(parent).as_slice(), menu.as_slice());
            let mut child = parent.clone();
            let step = apply(&mut child, action.clone());
            assert!(!matches!(
                step,
                sts2_core::StepResult::IllegalPlay | sts2_core::StepResult::InvalidTarget
            ));
            groups.entry(observable(&child)).or_default().push(child);
        }
        for (key, worlds) in groups {
            let mut history = self.history.clone();
            history.push((i, key));
            result
                .children
                .push((worlds.len(), Node { history, worlds }));
        }
        result
    }
    pub fn expand_many(&self) -> Vec<Expansion> {
        (0..self.legal().len()).map(|i| self.expand(i)).collect()
    }
}

impl Expansion {
    /// Uniform original-world multiplicity, with unresolved slots retained.
    pub fn sample(&self, seed: u64) -> Option<&Node> {
        use rand::{Rng, SeedableRng};
        let mut rng = rand::rngs::StdRng::seed_from_u64(seed);
        let mut rank = rng.gen_range(0..self.denominator);
        for (weight, node) in &self.children {
            if rank < *weight {
                return Some(node);
            }
            rank -= weight;
        }
        None
    }
}
pub fn regression() -> Value {
    let root = public_root();
    let origin = root.observe();
    let menu = root.legal();
    let mut rows = Vec::new();
    let mut pending = 0;
    let mut draw = 0;
    for (i, e) in root.expand_many().into_iter().enumerate() {
        assert_eq!(
            e.children.iter().map(|(m, _)| m).sum::<usize>() + e.unresolved,
            e.denominator
        );
        if matches!(menu[i], Action::PlayCard { hand_index: 3, .. }) {
            assert_eq!(e.children.len(), 3);
            draw += 1;
        }
        assert_eq!(
            e.sample(51).map(Node::semantic_key),
            e.sample(51).map(Node::semantic_key)
        );
        let mut details = Vec::new();
        for (m, n) in &e.children {
            for e2 in n.expand_many() {
                for (_, n2) in e2.children {
                    if n2.worlds[0].pending_choice.is_some() {
                        let choices = n2.expand_many();
                        assert!(choices.iter().all(|c| c.unresolved == 0));
                        pending += choices.len();
                    }
                }
            }
            details.push(json!([m, n.legal().len(), n.observe()]));
        }
        rows.push(json!([
            format!("{:?}", menu[i]),
            e.unresolved,
            e.denominator,
            details
        ]));
    }
    // Rebind the same instance after the preceding play shifts hand slots.
    fn pair(root: &Node, first: u32, second: u32) -> String {
        let mut n = root.clone();
        for uid in [first, second] {
            let s = &n.worlds[0];
            let i=n.legal().iter().position(|a|matches!(a,Action::PlayCard{hand_index,target} if s.player.hand[*hand_index as usize].get()==uid && target.unwrap_or(0)==0)).unwrap();
            let mut edge = n.expand(i);
            assert_eq!(edge.children.len(), 1);
            n = edge.children.pop().unwrap().1;
        }
        n.observe()
    }
    let ab = pair(&root, 1, 3);
    let ba = pair(&root, 3, 1);
    assert_ne!(ab, ba); // discard order is observable, even at equal damage and block
    let key = root.semantic_key();
    let mut table = std::collections::HashMap::new();
    table.insert(key.clone(), 0u32);
    let t = std::time::Instant::now();
    for _ in 0..1000 {
        assert_eq!(
            table.get(&std::hint::black_box(root.semantic_key())),
            Some(&0)
        );
    }
    let lookup = t.elapsed().as_nanos() / 1000;
    assert_eq!(origin, root.observe());
    assert!(
        draw > 0 && pending > 0,
        "draw={draw} pending={pending} menu={menu:?}"
    );
    json!({"key_lookup_ns":lookup as u64,"permutations":[ab,ba],"fixture":"fixed-ten-v1","legal_edges":rows,"resolved_prompt_actions":pending,"root_key":root.semantic_key()})
}
