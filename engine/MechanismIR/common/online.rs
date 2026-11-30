//! Public-observation adapter. Join these rows to the REP-0 state by snapshot-local zone/index.
use serde_json::Value;
use spire_engine::public::{Board, CardFact};
use std::collections::HashMap;
use sts2_core::cards::{CardTag, CardTags};

pub const WIDTH: usize = 14;
const ABSENT: i32 = i32::MIN;
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Span {
    pub start: u32,
    pub len: u32,
}
#[derive(Clone, Copy, Debug, Default)]
enum Preview {
    #[default]
    Unknown,
    BlockDamage,
    StrikeDamage,
    DiscardBlock,
}

pub struct CommonTable {
    pub records: Vec<[i16; WIDTH]>,
    pub spans: Vec<Span>,
    previews: Vec<Preview>,
    pub powers: HashMap<String, Span>,
}
impl CommonTable {
    pub fn load(bytes: &[u8], source: &str, card_slots: &HashMap<String, u32>) -> Self {
        let doc: Value = serde_json::from_slice(bytes).unwrap();
        assert_eq!(doc["schema"], "rep/common-1");
        assert_eq!(doc["source"], source);
        let columns="op subject reads writes amount base upgraded detail from_zone to_zone event condition lifetime emits";
        assert!(doc["columns"]
            .as_array()
            .unwrap()
            .iter()
            .map(|v| v.as_str().unwrap())
            .eq(columns.split_whitespace()));
        let records: Vec<[i16; WIDTH]> = serde_json::from_value(doc["rows"].clone()).unwrap();
        let symbols = doc["symbols"].as_array().unwrap();
        let mut spans = vec![Span::default(); card_slots.len()];
        let mut previews = vec![Preview::Unknown; card_slots.len()];
        let mut powers = HashMap::new();
        for (name, bounds) in doc["owners"].as_object().unwrap() {
            let [start, len]: [u32; 2] = serde_json::from_value(bounds.clone()).unwrap();
            let span = Span { start, len };
            let slice = &records[start as usize..(start + len) as usize];
            if let Some(kind) = name.strip_prefix("power/") {
                powers.insert(kind.to_owned(), span);
                continue;
            }
            let slot = card_slots[name] as usize;
            spans[slot] = span;
            for r in slice {
                if symbols[r[0] as usize] == "preview" {
                    previews[slot] = match symbols[r[7] as usize].as_str().unwrap() {
                        "player_block" => Preview::BlockDamage,
                        "five_zone_strikes" => Preview::StrikeDamage,
                        "block_plus_discard" => Preview::DiscardBlock,
                        _ => Preview::Unknown,
                    };
                }
            }
        }
        Self {
            records,
            spans,
            previews,
            powers,
        }
    }
    pub fn hand_row(
        &self,
        slot: usize,
        b: &Board,
        c: &CardFact,
        strike_count: &mut Option<Option<i32>>,
    ) -> [i32; 5] {
        let mut row = [slot as i32, c.base_cost.into(), c.cost, ABSENT, ABSENT];
        match self.previews[slot] {
            Preview::Unknown => {}
            Preview::BlockDamage => row[3] = b.block,
            Preview::StrikeDamage => {
                if let Some(n) = *strike_count.get_or_insert_with(|| strikes(b)) {
                    row[3] =
                        c.damage
                            .saturating_add(n.saturating_mul(if c.level > 0 { 3 } else { 2 }));
                }
            }
            Preview::DiscardBlock => {
                row[4] = c
                    .block
                    .saturating_add(i32::try_from(b.discard.len()).unwrap_or(i32::MAX))
            }
        }
        row
    }
    pub fn rules(&self, span: Span) -> &[[i16; WIDTH]] {
        &self.records[span.start as usize..(span.start + span.len) as usize]
    }
}
fn tagged(c: &CardFact) -> Option<bool> {
    let bits = c
        .tags
        .strip_prefix("CardTags(")?
        .strip_suffix(')')?
        .parse::<u16>()
        .ok()?;
    Some(CardTags(bits).contains(CardTag::Strike))
}
fn strikes(b: &Board) -> Option<i32> {
    // top and bottom are the pinned parts of draw; bag stores only the unknown middle.
    let visible = [&b.hand, &b.top, &b.bottom, &b.discard, &b.exhaust, &b.play];
    let mut count = 0usize;
    for c in visible.into_iter().flat_map(|z| z.iter()) {
        count = count.checked_add(usize::from(tagged(c)?))?;
    }
    for (c, n) in &b.bag {
        if tagged(c)? {
            count = count.checked_add(*n)?;
        }
    }
    count.try_into().ok()
}
#[derive(Debug, PartialEq)]
pub struct CommonState {
    // One per hand slot, in order: REP-0 static slot, base cost, effective cost,
    // pre-modifier damage, pre-modifier block. ABSENT denotes unavailable.
    pub hand: Vec<[i32; 5]>,
    // Public player power index, rule offset, rule count, current stacks.
    pub powers: Vec<[i32; 4]>,
    // Enemy-indexed, currently telegraphed modified per-hit damage and hit count.
    pub intents: Vec<[i32; 2]>,
    // Choice-indexed static slot, source zone, level and effective cost if public.
    pub choices: Vec<[i32; 4]>,
}
impl CommonState {
    /// Resolve a REP-0 bound source within this exact observation.
    pub fn action_span(
        &self,
        source: Option<(u8, usize)>,
        deck: &[CardFact],
        slots: &HashMap<String, u32>,
        cache: &CommonTable,
    ) -> Option<Span> {
        let index = match source? {
            (2, j) => self.hand[j][0] as usize,
            (11, j) => usize::try_from(self.choices[j][0]).ok()?,
            (1, j) => slots[&deck[j].kind] as usize,
            _ => return None,
        };
        Some(cache.spans[index])
    }
    pub fn bytes(&self) -> usize {
        self.hand.len() * 20
            + self.powers.len() * 16
            + self.intents.len() * 8
            + self.choices.len() * 16
    }
}
pub fn encode(
    board: Option<&Board>,
    slots: &HashMap<String, u32>,
    table: &CommonTable,
) -> CommonState {
    let mut state = CommonState {
        hand: vec![],
        powers: vec![],
        intents: vec![],
        choices: vec![],
    };
    let Some(b) = board else {
        return state;
    };
    let mut strike_count = None;
    state.hand.reserve_exact(b.hand.len());
    for c in &b.hand {
        let slot = slots[&c.kind] as usize;
        state
            .hand
            .push(table.hand_row(slot, b, c, &mut strike_count));
    }
    state.intents = b
        .enemies
        .iter()
        .map(|enemy| match (&enemy.intent, enemy.attack) {
            (Some(_), Some((damage, hits))) => [damage, i32::from(hits)],
            _ => [ABSENT, ABSENT],
        })
        .collect();
    if let Some(choice) = &b.choice {
        state.choices = choice
            .options
            .iter()
            .map(|(_, _, card, zone)| {
                let source = match zone.as_deref() {
                    Some("Hand") => 2,
                    Some("Discard") => 3,
                    Some("Exhaust") => 4,
                    Some("Play") => 5,
                    Some("Draw") => 12,
                    _ => ABSENT,
                };
                card.as_ref().map_or([ABSENT, source, ABSENT, ABSENT], |c| {
                    [slots[&c.kind] as i32, source, c.level.into(), c.cost]
                })
            })
            .collect();
    }
    for (index, (power, amount)) in b.powers.iter().enumerate() {
        if let Some(span) = table.powers.get(power) {
            state
                .powers
                .push([index as i32, span.start as i32, span.len as i32, *amount]);
        }
    }
    state
}
