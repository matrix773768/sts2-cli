// These variables are reached by synchronous engine callbacks. Exchange the
// owned values around each poll without keeping any TLS borrow across an await.
#[derive(Default)]
pub(super) struct PollLocals {
    roots: (u32, std::collections::BTreeMap<usize, Driver>),
    boundaries: Vec<Value>,
    expected: Option<(usize, Value)>,
    history: bool,
    packets: Vec<Value>,
    future: bool,
    plan: Option<sts2_core::CombatState>,
    costs: [usize; 5],
    legacy: [usize; 4],
    meters: perf21::PoolMeters,
    actor: [u64;2],
}

thread_local! { static TP4_ACTOR_COUNTS: std::cell::Cell<[u64;2]>=const { std::cell::Cell::new([0;2]) }; }

impl PollLocals {
    pub(super) fn swap(&mut self) {
        macro_rules! exchange {
            ($tls:ident, $member:ident) => {
                $tls.with_borrow_mut(|local| std::mem::swap(local, &mut self.$member));
            };
        }
        exchange!(AUDIT_ROOTS, roots);
        exchange!(BOUNDARIES, boundaries);
        exchange!(EXPECT_C, expected);
        exchange!(HIST_PACKETS, packets);
        exchange!(PLAN_C, plan);
        exchange!(SEARCH_COST, costs);
        exchange!(LEGACY, legacy);
        self.history = HIST_ENABLED.replace(self.history);
        self.future = FUTURE_ON.replace(self.future);
        self.actor = TP4_ACTOR_COUNTS.replace(self.actor);
        self.meters.swap();
    }

    pub(super) fn actor_checks(&self) -> [u64;2] { self.actor }
}

fn tp4_main_actor(actor: &Policy<'_>, packed: &Packed, graph: &Graph, outside: bool,
                  temp: f32, raw: bool) -> Prediction {
    static SHADOW:std::sync::OnceLock<bool>=std::sync::OnceLock::new();
    let prediction=actor.1.lock().unwrap().run_phase(packed,graph,outside,temp,raw);
    if !*SHADOW.get_or_init(||std::env::var_os("TP4_ACTOR_SHADOW").is_some()) { return prediction; }
    let logits=&prediction.logits;
    let reference=Policy::new(actor.0).1.lock().unwrap().run_phase(packed,graph,outside,temp,raw).logits;
    if logits.len()!=reference.len() || logits.iter().zip(&reference).any(|(a,b)|a.to_bits()!=b.to_bits()) {
        tp2_first_difference("tp4_actual_logits",(packed,graph,logits,reference));
    }
    let mut counts=TP4_ACTOR_COUNTS.get();
    counts[0]+=1;
    counts[1]+=logits.len() as u64;
    TP4_ACTOR_COUNTS.set(counts);
    prediction
}
