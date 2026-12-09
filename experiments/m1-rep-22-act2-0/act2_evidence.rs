use serde_json::{json, Value};
use spire_engine::{entity_input::{Driver, Frame}, environment::Outcome, outer_value};
use sts2_core::RunAction;

#[derive(Default)]
pub struct Milestones {
    pub boss1: Option<Value>,
    pub act2_open: Option<Value>,
    pub act2_ready: Option<Value>,
    pub boss2: Option<Value>,
}

fn receipt(driver: &Driver, frame: &Frame, step: usize) -> Value {
    let view = frame.view();
    json!({"step": step, "state": outer_value::snapshot(driver, frame),
        "map": view.map, "legal": view.menu.iter().enumerate()
            .filter(|(index, _)| view.masked != Some(*index))
            .map(|(_, action)| format!("{action:?}")).collect::<Vec<_>>(),
        "rng_fingerprint": outer_value::act2_rng_stamp(driver)})
}

impl Milestones {
    pub fn record(&mut self, driver: &Driver, next: &Frame, step: usize, won_boss: u8) {
        if won_boss == 1 {
            assert!(self.boss1.is_none());
            self.boss1 = Some(receipt(driver, next, step));
        }
        if next.view().run.act == 2 {
            if self.act2_open.is_none() {
                self.act2_open = Some(receipt(driver, next, step));
            }
            let view = next.view();
            if self.act2_ready.is_none() && view.combat.is_none()
                && view.menu.iter().enumerate().any(|(i, action)| {
                    view.masked != Some(i) && matches!(action, RunAction::Move { .. })
                }) {
                self.act2_ready = Some(receipt(driver, next, step));
            }
        }
        if won_boss == 2 {
            assert!(self.boss2.is_none());
            self.boss2 = Some(receipt(driver, next, step));
        }
    }

    pub fn value(&self) -> Value {
        json!({"boss1": self.boss1, "act2_open": self.act2_open,
              "act2_ready": self.act2_ready, "boss2": self.boss2})
    }
}

pub fn replay(seed: u32, tape: &[Value]) -> Value {
    let mut native = Driver::new(seed);
    let mut frame = native.observe();
    let mut marks = Milestones::default();
    for (index, action) in tape.iter().enumerate() {
        let Some(raw) = action.as_u64().map(|v| v as usize) else {
            return json!({"failure": "noninteger action", "step": index});
        };
        let Some(legal) = (0..frame.view().menu.len()).find(|&i| frame.native_index(i) == Some(raw)) else {
            return json!({"failure": "unbound action", "step": index});
        };
        let before = native.environment().encounter();
        let old_floor = frame.view().run.floor;
        let next = match native.step(&frame, legal) {
            Ok(next) => next,
            Err(outcome) => return json!({"failure": format!("{outcome:?}"), "step": index}),
        };
        let changed = before != native.environment().encounter() || old_floor != next.view().run.floor;
        let boss = if changed && native.environment().outcome() != Some(Outcome::Death) {
            before.map_or(0, |encounter| encounter.2)
        } else { 0 };
        if boss != 0 || next.view().run.act==2 {
            marks.record(&native, &next, index+1, boss);
        }
        frame = next;
    }
    json!({"milestones": marks.value(), "end": outer_value::snapshot(&native, &frame),
        "steps": tape.len(), "death": native.environment().outcome()==Some(Outcome::Death)})
}
