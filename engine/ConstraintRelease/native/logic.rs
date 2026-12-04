use super::{BTreeMap, BTreeSet, Card, Enemy, Played};

#[derive(Clone, Debug, Eq, PartialEq, Ord, PartialOrd, serde::Serialize)]
pub(super) enum Change {
    Use(Card, bool),
    Swap(Card, Card),
    Target(Card, Option<Enemy>),
    Before(Card, Card),
    Unlock(Card, Card),
    Native(Vec<usize>, usize),
}

impl Change {
    pub(super) fn dimension(&self) -> usize {
        match self {
            Self::Use(..) | Self::Swap(..) => 0,
            Self::Target(..) => 1,
            Self::Before(..) | Self::Unlock(..) => 2,
            Self::Native(..) => 3,
        }
    }
}

pub(super) fn pair(a: Card, b: Card) -> (Card, Card) {
    (a.min(b), a.max(b))
}

#[derive(Clone, Debug, Default, Eq, PartialEq, Ord, PartialOrd)]
pub(super) struct Hypothesis {
    use_lock: BTreeMap<Card, bool>,
    pub(super) targets: BTreeMap<Card, Option<Enemy>>,
    pub(super) before: BTreeSet<(Card, Card)>,
    pub(super) open_order: BTreeSet<(Card, Card)>,
    native: BTreeMap<Vec<usize>, usize>,
    identity_prefix: Vec<usize>,
}

impl Hypothesis {
    pub(super) fn usage(&self, card: Card) -> Option<bool> {
        self.use_lock.get(&card).copied()
    }

    fn set_usage(&mut self, card: Card, used: bool) -> bool {
        if self.usage(card).is_some_and(|previous| previous != used) { return false; }
        self.use_lock.insert(card, used);
        true
    }

    fn order_cycle(&self, from: Card, target: Card) -> bool {
        let mut explored = BTreeSet::new();
        let mut visit = vec![from];
        while let Some(card) = visit.pop() {
            if card == target { return true; }
            if explored.insert(card) {
                visit.extend(self.before.iter().filter_map(|&(a, b)| (a == card).then_some(b)));
            }
        }
        false
    }

    pub(super) fn with(&self, change: &Change) -> Result<Self, &'static str> {
        let mut next = self.clone();
        let valid = match change {
            Change::Use(card, chosen) => next.set_usage(*card, *chosen),
            Change::Swap(drop, add) => next.set_usage(*drop, false) && next.set_usage(*add, true),
            Change::Target(card, enemy) => {
                let consistent = next.targets.get(card).is_none_or(|previous| previous == enemy);
                if consistent { next.targets.insert(*card, *enemy); }
                consistent && next.set_usage(*card, true)
            }
            Change::Before(a, b) => {
                if next.order_cycle(*b, *a) { return Err("order_cycle"); }
                next.before.insert((*a, *b));
                next.set_usage(*a, true) && next.set_usage(*b, true)
            }
            Change::Unlock(a, b) => {
                if next.before.contains(&(*a, *b)) || next.before.contains(&(*b, *a)) { return Err("hard_order"); }
                next.open_order.insert(pair(*a, *b));
                true
            }
            Change::Native(prefix, action) => {
                let consistent = next.native.get(prefix).is_none_or(|previous| previous == action);
                if consistent { next.native.insert(prefix.clone(), *action); }
                consistent
            }
        };
        if !valid { return Err("explicit_constraint_conflict"); }
        if &next == self { return Err("same_hypothesis"); }
        Ok(next)
    }

    pub(super) fn forced_native(&self, path: &[usize]) -> Option<usize> {
        self.native.get(path).copied().or_else(||self.native.keys().chain(std::iter::once(&self.identity_prefix)).find_map(|prefix| {
            if prefix.starts_with(path) { prefix.get(path.len()).copied() } else {None}
        }))
    }

    pub(super) fn guard_identity(&mut self, origin: &[usize]) -> Result<(), &'static str> {
        if origin.starts_with(&self.identity_prefix) {
            self.identity_prefix = origin.to_vec();
        } else if !self.identity_prefix.starts_with(origin) {
            return Err("identity_origin_conflict");
        }
        Ok(())
    }

    pub(super) fn identity_origin(&self) -> &[usize] {
        &self.identity_prefix
    }

    pub(super) fn valid(&self, played: &[Played], path: &[usize], complete: bool) -> Result<(), &'static str> {
        let overlap = path.len().min(self.identity_prefix.len());
        if path[..overlap] != self.identity_prefix[..overlap] || complete && overlap < self.identity_prefix.len() {
            return Err("identity_prefix_changed");
        }
        let first = |card| played.iter().position(|p| p.card == card);
        for (&card, &required) in &self.use_lock {
            let seen = first(card).is_some();
            if seen && !required { return Err("excluded_card_used"); }
            if complete && required && !seen { return Err("required_card_missing"); }
        }
        for (&card, &target) in &self.targets {
            if first(card).is_some_and(|i| played[i].target != target) { return Err("required_target_changed"); }
        }
        for &(a, b) in &self.before {
            if let Some(pos) = first(b) {
                if first(a).is_none_or(|i| i >= pos) { return Err("required_order_changed"); }
            }
        }
        for (prefix, &action) in &self.native {
            let n = prefix.len().min(path.len());
            if path[..n] != prefix[..n] || path.get(n).is_some_and(|&actual| actual != action) {
                return Err("required_native_prefix_changed");
            }
            if complete && path.len() <= prefix.len() { return Err("required_native_action_missing"); }
        }
        Ok(())
    }
}
