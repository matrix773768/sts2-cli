use super::*;
use crate::public::{Board, CardFact};
use online::Span;
use Kind as K;
use Zone as Z;

#[derive(Default)]
pub struct Encoder {
    sample: Sample,
    index: Vec<Vec<i32>>,
}
pub struct Prepared<'a> {
    pub(super) enc: &'a mut Encoder,
    pub(super) v: View<'a>,
}
impl Prepared<'_> {
    pub fn state(&self) -> &Sample {
        &self.enc.sample
    }
}
impl Encoder {
    pub fn with_capacity(
        entities: usize,
        values: usize,
        text_bytes: usize,
        actions: usize,
    ) -> Self {
        Self {
            sample: Sample::with_capacity(entities, values, text_bytes, actions),
            index: Vec::new(),
        }
    }
    pub fn prepare<'a>(&'a mut self, v: View<'a>, assets: &Assets) -> Prepared<'a> {
        self.sample.clear();
        self.index.resize_with(Z::Other as usize + 1, Vec::new);
        for z in &mut self.index {
            z.clear();
        }
        Writer { e: self, a: assets }.state(v);
        Prepared { enc: self, v }
    }
    pub fn encode<'a>(&'a mut self, v: View<'_>, assets: &Assets) -> &'a Sample {
        self.prepare(v, assets).finish();
        &self.sample
    }
    pub(super) fn find(&self, z: Z, i: usize) -> i32 {
        self.index[z as usize].get(i).copied().unwrap_or(M)
    }
    pub(super) fn data(&mut self) -> &mut Sample {
        &mut self.sample
    }
    pub(super) fn rules(&self, src: i32) -> (i32, i32) {
        self.sample
            .entities
            .get(src as usize)
            .map_or((M, 0), |r| (r.rule_offset, r.rule_count))
    }
}
struct Writer<'a> {
    e: &'a mut Encoder,
    a: &'a Assets,
}
impl Writer<'_> {
    fn atom(&mut self, s: &str) -> i32 {
        if let Some(&i) = self.a.atoms.get(s) {
            return i;
        }
        let b = &mut self.e.sample.text;
        let off = i32::try_from(b.len()).unwrap();
        b.extend_from_slice(&u32::try_from(s.len()).unwrap().to_le_bytes());
        b.extend_from_slice(s.as_bytes());
        -1 - off
    }
    fn node(&mut self, k: K, z: Z, i: usize, parent: i32, id: Option<&str>, values: &[i32]) -> i32 {
        let identity = id.map_or(M, |s| self.atom(s));
        let s = &mut self.e.sample;
        let n = i32::try_from(s.entities.len()).unwrap();
        s.entities.push(Entity {
            kind: k as i32,
            zone: z as i32,
            position: i.try_into().unwrap(),
            parent,
            identity,
            value_offset: s.values.len().try_into().unwrap(),
            value_count: values.len().try_into().unwrap(),
            rule_offset: M,
            rule_count: 0,
        });
        s.values.extend_from_slice(values);
        if z != Z::Other {
            let list = &mut self.e.index[z as usize];
            if i >= list.len() {
                list.resize(i + 1, M)
            }
            list[i] = n;
        }
        n
    }
    fn span(&mut self, idx: i32, s: Span) {
        let e = &mut self.e.sample.entities[idx as usize];
        e.rule_offset = s.start as i32;
        e.rule_count = s.len as i32;
    }
    fn card(
        &mut self,
        z: Z,
        i: usize,
        owner: i32,
        id: &str,
        level: i32,
        ct: i32,
        c: Option<&CardFact>,
        pre: (i32, i32),
    ) -> i32 {
        let mut v = [M; 15];
        let slot = self.a.card_slots.get(id).copied();
        v[0] = slot.map_or(M, |s| s as i32);
        v[1] = ct;
        v[2] = level;
        if let Some(c) = c {
            v[3..9].copy_from_slice(&[
                i32::from(c.base_cost),
                c.cost,
                c.damage,
                c.block,
                c.replay,
                self.atom(&c.card_type),
            ]);
            v[9] = self.atom(&c.target);
            v[10] = self.atom(&c.affliction);
            v[11] = self.atom(&c.keywords);
            v[12] = c
                .tags
                .strip_prefix("CardTags(")
                .and_then(|s| s.strip_suffix(')'))
                .and_then(|s| s.parse().ok())
                .expect("frozen CardTags");
        }
        v[13] = pre.0;
        v[14] = pre.1;
        let n = self.node(K::Card, z, i, owner, Some(id), &v);
        if let Some(s) = slot {
            self.span(n, self.a.common.spans[s as usize])
        }
        if let Some(c) = c {
            for (j, (amount, flags)) in c.cost_modifiers.iter().enumerate() {
                self.node(
                    K::Modifier,
                    Z::Other,
                    j,
                    n,
                    None,
                    &[(*amount).into(), (*flags).into()],
                );
            }
            self.pairs(K::Enchant, n, &c.enchantments);
            self.pairs(K::Variable, n, &c.variables);
        }
        n
    }
    fn fact(
        &mut self,
        z: Z,
        i: usize,
        owner: i32,
        c: &CardFact,
        ct: usize,
        pre: (i32, i32),
    ) -> i32 {
        self.card(
            z,
            i,
            owner,
            &c.kind,
            c.level.into(),
            ct.try_into().unwrap(),
            Some(c),
            pre,
        )
    }
    fn pairs(&mut self, k: K, owner: i32, pairs: &[(String, i32)]) {
        for (i, (s, v)) in pairs.iter().enumerate() {
            self.node(k, Z::Other, i, owner, Some(s), &[*v]);
        }
    }
    fn inventory(
        &mut self,
        owner: i32,
        rz: Z,
        pz: Z,
        relics: &[(String, Option<i32>)],
        potions: &[String],
        slots: &[u8],
    ) {
        for (i, (s, v)) in relics.iter().enumerate() {
            self.node(K::Relic, rz, i, owner, Some(s), &[v.unwrap_or(M)]);
        }
        for (i, s) in potions.iter().enumerate() {
            self.node(
                K::Potion,
                pz,
                i,
                owner,
                Some(s),
                &[slots.get(i).map_or(M, |v| (*v).into())],
            );
        }
    }
    fn powers(&mut self, z: Z, owner: i32, p: &[(String, i32)]) {
        for (i, (s, v)) in p.iter().enumerate() {
            let n = self.node(K::Power, z, i, owner, Some(s), &[*v]);
            if let Some(&span) = self.a.common.powers.get(s) {
                self.span(n, span)
            }
        }
    }
    fn state(&mut self, v: View<'_>) {
        let r = v.run;
        let root = self.node(
            K::Run,
            Z::Run,
            0,
            M,
            Some(&r.phase),
            &[
                r.floor,
                r.act.into(),
                r.hp,
                r.max_hp,
                r.gold,
                r.belt_capacity,
            ],
        );
        for (i, c) in r.deck.iter().enumerate() {
            self.fact(Z::Deck, i, root, c, 1, (M, M));
        }
        self.inventory(
            root,
            Z::RunRelic,
            Z::RunPotion,
            &r.relics,
            &r.potions,
            &r.potion_slots,
        );
        for (i, (xy, kind, edges)) in v.map.iter().enumerate() {
            let n = self.node(K::MapNode, Z::Map, i, root, Some(kind), &[xy.0, xy.1]);
            self.e
                .sample
                .values
                .extend(edges.iter().map(|e| i32::from(*e)));
            self.e.sample.entities[n as usize].value_count += edges.len() as i32;
        }
        for (i, (x, y)) in r.route.iter().enumerate() {
            self.node(K::Route, Z::Route, i, root, None, &[*x, *y]);
        }
        for (i, s) in v.history.iter().enumerate() {
            self.node(K::History, Z::History, i, root, Some(s), &[]);
        }
        if let Some(b) = v.combat {
            self.board(root, b, v);
        }
        if let Some(s) = &r.event {
            self.node(K::Event, Z::Event, 0, root, Some(s), &[]);
        }
        for (i, (s, d, en, lethal)) in r.options.iter().enumerate() {
            let desc = self.atom(d);
            self.node(
                K::EventOption,
                Z::EventOption,
                i,
                root,
                Some(s),
                &[desc, (*en).into(), (*lethal).into()],
            );
        }
        for action in v.menu {
            match *action {
                sts2_core::run_manager::RunAction::EventChoice { idx }
                    if idx >= r.options.len() =>
                {
                    self.node(K::MenuOption, Z::EventOption, idx, root, None, &[]);
                }
                sts2_core::run_manager::RunAction::BlitzChoice { idx } => {
                    self.node(K::MenuOption, Z::Blitz, idx, root, None, &[]);
                }
                _ => {}
            }
        }
        for (i, s) in r.rest_options.iter().enumerate() {
            self.node(K::Rest, Z::Rest, i, root, Some(s), &[]);
        }
        for (idx, s) in &r.rewards {
            let mut parts = s.split('/');
            let kind = parts.next().unwrap();
            let arg = parts.next();
            let amt = if matches!(kind, "Gold" | "Remove") {
                arg.and_then(|v| v.parse().ok()).unwrap_or(M)
            } else {
                M
            };
            let n = self.node(
                K::Reward,
                Z::Reward,
                *idx,
                root,
                Some(kind),
                &[*idx as i32, amt],
            );
            if let Some(a) = arg {
                match kind {
                    "Card" => {
                        self.card(
                            Z::Other,
                            0,
                            n,
                            a,
                            i32::from(parts.next() == Some("true")),
                            1,
                            None,
                            (M, M),
                        );
                    }
                    "Chest" | "Relic" => {
                        self.node(K::Relic, Z::Other, 0, n, Some(a), &[M]);
                    }
                    "Potion" => {
                        self.node(K::Potion, Z::Other, 0, n, Some(a), &[M]);
                    }
                    _ => {}
                }
            }
        }
        for (i, (s, up)) in r.card_reward.iter().enumerate() {
            let n = self.card(Z::CardReward, i, root, s, (*up).into(), 1, None, (M, M));
            if let Some(p) = r.card_reward_enchants.get(i) {
                self.pairs(K::Enchant, n, p);
            }
        }
        if let Some(bundles) = &r.card_reward_bundles {
            for (i, b) in bundles.iter().enumerate() {
                let n = self.node(K::Bundle, Z::Bundle, i, root, None, &[]);
                for (j, s) in b.iter().enumerate() {
                    self.card(Z::BundleCard, j, n, s, M, 1, None, (M, M));
                }
            }
        }
        for (i, s) in r.boss_relics.iter().enumerate() {
            self.node(K::Relic, Z::BossRelic, i, root, Some(s), &[M]);
        }
        if let Some(shop) = &r.shop {
            let sh = self.node(
                K::Shop,
                Z::Shop,
                0,
                root,
                None,
                &[shop.removal_cost, shop.removal_used.into()],
            );
            for (i, (c, price, sale)) in shop.cards.iter().enumerate() {
                let n = self.node(
                    K::Product,
                    Z::ShopCard,
                    i,
                    sh,
                    None,
                    &[
                        *price,
                        (*sale).into(),
                        (c.is_some() && sts2_core::shop::is_shop_entry_available(*price)).into(),
                    ],
                );
                if let Some(c) = c {
                    self.fact(Z::ShopCard, i, n, c, 1, (M, M));
                }
            }
            for (z, items) in [(Z::ShopRelic, &shop.relics), (Z::ShopPotion, &shop.potions)] {
                for (i, (s, p)) in items.iter().enumerate() {
                    self.node(
                        K::Product,
                        z,
                        i,
                        sh,
                        s.as_deref(),
                        &[
                            *p,
                            M,
                            (s.is_some() && sts2_core::shop::is_shop_entry_available(*p)).into(),
                        ],
                    );
                }
            }
        }
        for (i, &pos) in r
            .deck_selected
            .iter()
            .chain(&v.offers.extra_picks)
            .enumerate()
        {
            let x = self.e.find(Z::Deck, pos);
            self.node(K::Selected, Z::DeckPick, i, root, None, &[x]);
        }
        let o = v.offers;
        if let Some((min, max)) = o.deck_bounds {
            self.node(
                K::DeckChoice,
                Z::Other,
                0,
                root,
                None,
                &[min as i32, max as i32],
            );
        }
        if let Some((min, max)) = o.grant_bounds {
            let n = self.node(K::Grant, Z::Grant, 0, root, None, &[min as i32, max as i32]);
            for (i, c) in o.grant.iter().enumerate() {
                self.fact(Z::GrantCard, i, n, c, 1, (M, M));
            }
        }
        if let Some((s, wax)) = &o.relic {
            self.node(
                K::OfferedRelic,
                Z::OfferedRelic,
                0,
                root,
                Some(s),
                &[(*wax).into()],
            );
        }
        if let Some(s) = &o.swap {
            self.node(K::Swap, Z::Swap, 0, root, Some(s), &[]);
        }
        for (i, s) in &o.chest {
            self.node(K::Relic, Z::Chest, *i, root, Some(s), &[M]);
        }
    }
    fn board(&mut self, root: i32, b: &Board, v: View<'_>) {
        let player = self.node(
            K::Player,
            Z::Combat,
            0,
            root,
            Some(&b.phase),
            &[
                b.hp,
                b.max_hp,
                b.block,
                b.energy,
                b.max_energy,
                b.round as i32,
                b.turn as i32,
                b.stars.into(),
                b.gold,
                b.terminal.map_or(M, i32::from),
            ],
        );
        let mut strikes = None;
        for (z, pile) in [
            (Z::Hand, &b.hand),
            (Z::Discard, &b.discard),
            (Z::Exhaust, &b.exhaust),
            (Z::Play, &b.play),
            (Z::Top, &b.top),
            (Z::Bottom, &b.bottom),
        ] {
            for (i, c) in pile.iter().enumerate() {
                let mut pre = (M, M);
                if z == Z::Hand {
                    if let Some(slot) = self.a.card_slots.get(&c.kind) {
                        let row = self.a.common.hand_row(*slot as usize, b, c, &mut strikes);
                        pre = (row[3], row[4]);
                    }
                }
                self.fact(z, i, player, c, 1, pre);
            }
        }
        for (i, (c, count)) in b.bag.iter().enumerate() {
            self.fact(Z::Bag, i, player, c, *count, (M, M));
        }
        self.powers(Z::PlayerPower, player, &b.powers);
        self.inventory(
            player,
            Z::CombatRelic,
            Z::CombatPotion,
            &b.relics,
            &b.potions,
            &b.potion_slots,
        );
        for (i, e) in b.enemies.iter().enumerate() {
            let intent = e.intent.as_ref().map_or(M, |s| self.atom(s));
            let prev = e.previous_intent.as_ref().map_or(M, |s| self.atom(s));
            let (d, h) = e
                .intent
                .as_ref()
                .and(e.attack)
                .map_or((M, M), |(d, h)| (d, h.into()));
            let n = self.node(
                K::Enemy,
                Z::Enemy,
                i,
                player,
                Some(&e.kind),
                &[
                    e.hp,
                    e.max_hp,
                    e.block,
                    intent,
                    prev,
                    e.consecutive.into(),
                    d,
                    h,
                ],
            );
            self.powers(Z::EnemyPower, n, &e.powers);
            for (j, s) in e.visible_intents.iter().enumerate() {
                self.node(K::Intent, Z::Other, j, n, Some(s), &[]);
            }
        }
        if let Some(q) = &b.choice {
            let n = self.node(
                K::Choice,
                Z::Choice,
                0,
                player,
                Some(&q.kind),
                &[q.min.into(), q.max.into(), q.skip.into()],
            );
            for (i, (s, up, c, zone)) in q.options.iter().enumerate() {
                let z = zone.as_deref();
                let za = z.map_or(M, |s| self.atom(s));
                let src =
                    v.offers
                        .choice_positions
                        .get(i)
                        .copied()
                        .flatten()
                        .map_or(M, |j| match z {
                            Some("Hand") => self.e.find(Z::Hand, j),
                            Some("Discard") => self.e.find(Z::Discard, j),
                            Some("Exhaust") => self.e.find(Z::Exhaust, j),
                            Some("Play") => self.e.find(Z::Play, j),
                            _ => M,
                        });
                let opt = self.node(
                    K::Option,
                    Z::ChoiceOption,
                    i,
                    n,
                    Some(s),
                    &[
                        (*up).into(),
                        za,
                        src,
                        q.picked.iter().any(|p| usize::from(*p) == i).into(),
                    ],
                );
                let card = self.card(
                    Z::Other,
                    0,
                    opt,
                    c.as_ref().map_or(s, |c| &c.kind),
                    c.as_ref().map_or((*up).into(), |c| c.level.into()),
                    1,
                    c.as_ref(),
                    (M, M),
                );
                let (start, len) = self.e.rules(card);
                self.e.sample.entities[opt as usize].rule_offset = start;
                self.e.sample.entities[opt as usize].rule_count = len;
            }
            for (i, p) in q.picked.iter().enumerate() {
                let chosen = self.e.find(Z::ChoiceOption, usize::from(*p));
                self.node(K::Pick, Z::Other, i, n, None, &[chosen]);
            }
        }
    }
}
