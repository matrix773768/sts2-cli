use serde_json::{json, Value};
use spire_engine::public::{Board, CardFact};
use std::collections::{hash_map::Entry, HashMap};
use std::cell::Cell;
use std::sync::OnceLock;
use std::time::Instant;

thread_local! { static CHECKS: Cell<[u64;4]> = const {Cell::new([0;4])}; }
static VERIFY:OnceLock<bool>=OnceLock::new();
pub(super) fn take_checks()->[u64;4] {CHECKS.with(|c|c.replace([0;4]))}

// A dictionary belongs to exactly one already-generated menu. Indices denote
// complete CardFact values, never physical card instances or world states.
#[derive(Default)]
pub(super) struct CardTable {
    ids: HashMap<CardFact, usize>,
    pub(super) rows: Vec<Value>,
}

impl CardTable {
    fn id(&mut self, card: CardFact) -> usize {
        match self.ids.entry(card) {
            Entry::Occupied(slot) => *slot.get(),
            Entry::Vacant(slot) => {
                let index = self.rows.len();
                self.rows.push(json!(slot.key()));
                slot.insert(index);
                index
            }
        }
    }

    pub(super) fn encode(&mut self, board: Board) -> Value {
        if !*VERIFY.get_or_init(||std::env::var_os("FAST1_VERIFY_LOGITS").is_some()) {
            return self.encode_once(board)
        }
        let flip=CHECKS.with(|c|c.get()[0]%2==1);
        let reference=board.clone();
        let full=||{let t=Instant::now();let x=json!(reference);(x,t.elapsed().as_nanos() as u64)};
        let before=if flip {Some(full())} else {None};
        let t=Instant::now();
        let compact=self.encode_once(board);
        let compact_ns=t.elapsed().as_nanos() as u64;
        let (original,original_ns)=before.unwrap_or_else(full);
        let t=Instant::now();
        let mut decoded=compact.clone();
        self.expand(&mut decoded);
        let expand_ns=t.elapsed().as_nanos() as u64;
        assert_eq!(decoded,original);
        CHECKS.with(|counter|{
            let mut totals=counter.get();
            for (x,v) in totals.iter_mut().zip([1,original_ns,compact_ns,expand_ns]) {*x+=v;}
            counter.set(totals);
        });
        compact
    }

    fn encode_once(&mut self, mut board: Board) -> Value {
        let zones = [
            ("hand", std::mem::take(&mut board.hand)),
            ("discard", std::mem::take(&mut board.discard)),
            ("exhaust", std::mem::take(&mut board.exhaust)),
            ("play", std::mem::take(&mut board.play)),
            ("top", std::mem::take(&mut board.top)),
            ("bottom", std::mem::take(&mut board.bottom)),
        ];
        let bag = std::mem::take(&mut board.bag);
        let mut value = json!(board);
        for (zone, cards) in zones {
            value[zone] = json!(cards.into_iter().map(|c| self.id(c)).collect::<Vec<_>>());
        }
        value["bag"] = json!(bag.into_iter().map(|(c,n)| (self.id(c),n)).collect::<Vec<_>>());
        value
    }

    pub(super) fn expand(&self, board: &mut Value) {
        if self.rows.is_empty() || board["terminal"] == true {
            return;
        }
        for zone in ["hand", "discard", "exhaust", "play", "top", "bottom"] {
            for index in board[zone].as_array_mut().expect("public card zone") {
                *index = self.rows[index.as_u64().expect("fact index") as usize].clone();
            }
        }
        for entry in board["bag"].as_array_mut().expect("public multiset") {
            entry[0] = self.rows[entry[0].as_u64().expect("fact index") as usize].clone();
        }
    }
}
