use spire_engine::environment::Observation;
use spire_engine::public::RunFacts;
use sts2_core::run_manager::RunAction;

#[derive(Clone, PartialEq)]
struct Screen(RunFacts, Vec<String>);

impl Screen {
    fn capture(o: &Observation) -> Self { Self(o.run.clone(), o.menu.clone()) }
    fn matches(&self, o: &Observation) -> bool { self.0 == o.run && self.1 == o.menu }
}

// Only an immediate, empty cancel of a selector opened by a real RestOption
// can certify a reversible interface edge. Resources, menu, targets, and
// previously picked cards must all agree before a later cancel is masked.
#[derive(Default)]
pub struct Navigation {
    open: Option<(Screen, usize, Screen)>,
    returned: Vec<(Screen, usize, Screen)>,
    pub cycles: usize,
    pub repeat_streak: usize,
}

impl Navigation {
    pub fn mask_cancel(&self, o: &Observation) -> bool {
        self.open.as_ref().is_some_and(|(parent, idx, pending)| {
            pending.matches(o) && self.returned.iter().any(|x| x.0==*parent && x.1==*idx && x.2==*pending)
        })
    }

    pub fn observe(&mut self, before: &Observation, action: RunAction, after: &Observation,
                   cancelable_after: bool) {
        if let Some((parent, idx, pending))=self.open.take() {
            if matches!(action, RunAction::ConfirmDeckSelection) && pending.matches(before)
                && parent.matches(after) {
                self.cycles+=1;
                self.repeat_streak+=1;
                if !self.returned.iter().any(|x| x.0==parent && x.1==idx && x.2==pending) {
                    self.returned.push((parent,idx,pending));
                }
                return;
            }
        }
        if let RunAction::RestOption{idx}=action {
            if cancelable_after && before.combat.is_none() && after.combat.is_none()
                && before.run.phase=="RestSite" && after.run.phase=="RestSite" {
                self.returned.retain(|x| x.0.matches(before));
                self.open=Some((Screen::capture(before),idx,Screen::capture(after)));
                return;
            }
        }
        self.returned.clear();
        self.repeat_streak=0;
    }
}
