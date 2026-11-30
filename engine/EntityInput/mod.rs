//! Versioned actor inputs for solo Ironclad. Only frame.rs sees the environment.
mod actions;
mod encode;
pub mod frame;
mod navigation;
#[allow(dead_code)]
mod online;
pub use encode::{Encoder, Prepared};
pub use frame::{Driver, Frame, View};
use std::collections::HashMap;
pub const SCHEMA: &str = include_str!("schema.json");
pub const M: i32 = i32::MIN;
#[derive(Copy, Clone, Debug, PartialEq, Eq)]
#[repr(i32)]
pub enum Kind {
    Run,
    Player,
    Card,
    Power,
    Relic,
    Potion,
    Enemy,
    Intent,
    Choice,
    Option,
    Modifier,
    Enchant,
    Variable,
    MapNode,
    Route,
    Event,
    EventOption,
    Reward,
    Shop,
    Product,
    Rest,
    Selected,
    Bundle,
    History,
    Grant,
    OfferedRelic,
    DeckChoice,
    Pick,
    MenuOption,
    Swap,
}
#[derive(Copy, Clone, Debug, PartialEq, Eq)]
#[repr(i32)]
pub enum Zone {
    Run,
    Combat,
    Deck,
    Hand,
    Discard,
    Exhaust,
    Play,
    Top,
    Bottom,
    Bag,
    Enemy,
    PlayerPower,
    EnemyPower,
    RunRelic,
    CombatRelic,
    RunPotion,
    CombatPotion,
    Choice,
    ChoiceOption,
    Map,
    Route,
    Event,
    EventOption,
    Reward,
    CardReward,
    Bundle,
    BundleCard,
    Shop,
    ShopCard,
    ShopRelic,
    ShopPotion,
    Rest,
    BossRelic,
    Grant,
    GrantCard,
    OfferedRelic,
    Chest,
    Swap,
    DeckPick,
    History,
    Blitz,
    Other,
}
#[derive(Copy, Clone, Debug, PartialEq, Eq)]
#[repr(i32)]
pub enum Verb {
    Move,
    PlayCard,
    EndTurn,
    CombatResolveChoice,
    CombatResolveChoiceTakeFirst,
    DrinkPotion,
    PickCardReward,
    PickRelicReward,
    SkipRelic,
    PickBossRelic,
    LeaveShop,
    ShopBuyCard,
    ShopBuyRelic,
    ShopBuyPotion,
    ShopRemoveCard,
    RestOption,
    SmithCard,
    PotionSwap,
    EventChoice,
    CollectTreasure,
    SacrificeCardReward,
    RemoveDeckCard,
    UpgradeDeckCard,
    TransformDeckCard,
    ConfirmDeckSelection,
    EnchantDeckCard,
    GrantDeckCard,
    BlitzChoice,
    TakeChestRelic,
    UsePotionOutOfCombat,
    DiscardPotion,
    TakeReward,
    SkipReward,
    ProceedRewards,
    Unhandled,
}
#[repr(C)]
#[derive(Copy, Clone, Debug, PartialEq, Eq)]
pub struct Entity {
    pub kind: i32,
    pub zone: i32,
    pub position: i32,
    pub parent: i32,
    pub identity: i32,
    pub value_offset: i32,
    pub value_count: i32,
    pub rule_offset: i32,
    pub rule_count: i32,
}
#[repr(C)]
#[derive(Copy, Clone, Debug, PartialEq, Eq)]
pub struct Action {
    pub kind: i32,
    pub native_menu_index: i32,
    pub arg0: i32,
    pub arg1: i32,
    pub source: i32,
    pub target: i32,
    pub rule_offset: i32,
    pub rule_count: i32,
}
pub struct Assets {
    pub symbols: Vec<String>,
    atoms: HashMap<String, i32>,
    pub card_slots: HashMap<String, u32>,
    pub card_static: Vec<[i64; 4]>,
    pub forms: Vec<Vec<Option<[i32; 14]>>>,
    pub common: online::CommonTable,
    pub enemy_species: HashMap<i32, i32>,
    pub mechanism_symbols: Vec<String>,
}
impl Assets {
    pub fn load() -> Self {
        use serde_json::Value;
        let doc: Value = serde_json::from_slice(include_bytes!("static.json")).unwrap();
        assert_eq!(doc["schema"], "rep/0.1");
        let mut keys: Vec<_> = doc["cards"].as_object().unwrap().keys().cloned().collect();
        keys.sort();
        let card_slots = keys
            .iter()
            .enumerate()
            .map(|(i, k)| (k.clone(), i as u32))
            .collect();
        let card_static = keys
            .iter()
            .map(|k| serde_json::from_value(doc["cards"][k].clone()).unwrap())
            .collect();
        let forms = serde_json::from_slice(include_bytes!("forms.json")).unwrap();
        let enemy_species = serde_json::from_slice(include_bytes!("enemies.json")).unwrap();
        let bytes = include_bytes!("common.json");
        let common = online::CommonTable::load(bytes, doc["source"].as_str().unwrap(), &card_slots);
        #[derive(serde::Deserialize)]
        struct Names {
            symbols: Vec<String>,
        }
        let mechanism_symbols = serde_json::from_slice::<Names>(bytes).unwrap().symbols;
        let symbols: Vec<String> = serde_json::from_slice(include_bytes!("symbols.json")).unwrap();
        let atoms = symbols
            .iter()
            .enumerate()
            .map(|(i, k)| (k.clone(), i as i32))
            .collect();
        Self {
            symbols,
            atoms,
            card_slots,
            card_static,
            forms,
            common,
            mechanism_symbols,
            enemy_species,
        }
    }
}
#[derive(Default, Debug, Clone, PartialEq, Eq)]
pub struct Sample {
    pub entities: Vec<Entity>,
    pub values: Vec<i32>,
    pub text: Vec<u8>,
    pub actions: Vec<Action>,
}
impl Sample {
    pub fn with_capacity(
        entities: usize,
        values: usize,
        text_bytes: usize,
        actions: usize,
    ) -> Self {
        Self {
            entities: Vec::with_capacity(entities),
            values: Vec::with_capacity(values),
            text: Vec::with_capacity(text_bytes),
            actions: Vec::with_capacity(actions),
        }
    }
    pub fn clear(&mut self) {
        self.entities.clear();
        self.values.clear();
        self.text.clear();
        self.actions.clear();
    }
    pub fn bytes(&self) -> usize {
        self.entities.len() * std::mem::size_of::<Entity>()
            + self.values.len() * 4
            + self.text.len()
            + self.actions.len() * std::mem::size_of::<Action>()
    }
}
#[repr(C)]
#[derive(Debug, Copy, Clone, PartialEq, Eq)]
pub struct Range {
    pub start: u32,
    pub len: u32,
}
impl Range {
    fn new(start: usize, len: usize) -> Self {
        Self {
            start: start.try_into().unwrap(),
            len: len.try_into().unwrap(),
        }
    }
    pub fn slice(&self) -> std::ops::Range<usize> {
        self.start as usize..self.start as usize + self.len as usize
    }
    pub fn global(&self, local: i32) -> Option<usize> {
        let i = u32::try_from(local).ok()?;
        (i < self.len).then(|| self.start as usize + i as usize)
    }
}
#[repr(C)]
#[derive(Debug, Copy, Clone, PartialEq, Eq)]
pub struct Ranges {
    pub entities: Range,
    pub values: Range,
    pub text: Range,
    pub actions: Range,
}
#[derive(Default)]
pub struct Batch {
    pub data: Sample,
    pub samples: Vec<Ranges>,
}
impl Batch {
    pub fn sample(&self, i: usize) -> Option<SampleView<'_>> {
        let r = self.samples.get(i)?;
        let d = &self.data;
        Some(SampleView {
            entities: &d.entities[r.entities.slice()],
            values: &d.values[r.values.slice()],
            text: &d.text[r.text.slice()],
            actions: &d.actions[r.actions.slice()],
        })
    }
    pub fn clear(&mut self) {
        self.data.clear();
        self.samples.clear();
    }
    pub fn push(&mut self, s: &Sample) -> Ranges {
        let d = &mut self.data;
        let r = Ranges {
            entities: Range::new(d.entities.len(), s.entities.len()),
            values: Range::new(d.values.len(), s.values.len()),
            text: Range::new(d.text.len(), s.text.len()),
            actions: Range::new(d.actions.len(), s.actions.len()),
        };
        d.entities.extend_from_slice(&s.entities);
        d.values.extend_from_slice(&s.values);
        d.text.extend_from_slice(&s.text);
        d.actions.extend_from_slice(&s.actions);
        self.samples.push(r);
        r
    }
}
#[derive(Clone, Copy)]
pub struct SampleView<'a> {
    pub entities: &'a [Entity],
    pub values: &'a [i32],
    pub text: &'a [u8],
    pub actions: &'a [Action],
}
impl<'a> SampleView<'a> {
    pub fn entity(&self, local: i32) -> Option<&'a Entity> {
        self.entities.get(usize::try_from(local).ok()?)
    }
    pub fn values_of(&self, e: &Entity) -> &'a [i32] {
        &self.values[e.value_offset as usize..e.value_offset as usize + e.value_count as usize]
    }
}
pub fn atom_text<'a>(id: i32, assets: &'a Assets, text: &'a [u8]) -> Option<&'a str> {
    if id == M {
        return None;
    }
    if id >= 0 {
        return assets.symbols.get(id as usize).map(String::as_str);
    }
    let at = (-1 - id) as usize;
    let n = u32::from_le_bytes(text.get(at..at + 4)?.try_into().ok()?) as usize;
    std::str::from_utf8(text.get(at + 4..at + 4 + n)?).ok()
}
