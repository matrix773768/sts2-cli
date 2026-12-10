#[derive(Default)]
pub struct PoolMeters {
    counts: Value,
    active: bool,
    duplicates: Option<DuplicateAudit>,
}

impl PoolMeters {
    pub fn swap(&mut self) {
        if self.counts.is_null() {
            self.counts = json!({});
        }
        COUNTS.with_borrow_mut(|slot| std::mem::swap(slot, &mut self.counts));
        DUPLICATES.with_borrow_mut(|slot| std::mem::swap(slot, &mut self.duplicates));
        self.active = ACTIVE.replace(self.active);
    }
}
