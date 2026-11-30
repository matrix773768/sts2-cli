// Joined to the isolated Environment implementation. Only the currently offered
// selector positions are resolved. Future replacements and outcomes are never read.
impl Environment {
    pub fn offered_deck_index(&self, action: &RunAction) -> Option<usize> {
        use RunAction::*;
        let r = &self.rm;
        let s = &r.run_state;
        let (idx, offer) = match *action {
            ShopRemoveCard { deck_idx } => return Some(deck_idx),
            SmithCard { idx } | UpgradeDeckCard { idx } => (idx, s.master_deck.iter()
                .enumerate().filter(|(_, c)| c.is_upgradable()).map(|(i, _)| i).collect()),
            RemoveDeckCard { idx } => (idx, s.removal_offer_order()),
            TransformDeckCard { idx } => (idx, r.transform_eligible_deck_indices()),
            EnchantDeckCard { idx } => (idx, r.enchant_eligible_deck_indices()),
            _ => return None,
        };
        let picked = r.deck_select_picked_deck_indices();
        Some(offer.into_iter().filter(|i| !picked.contains(i)).nth(idx)
            .expect("offered deck target must resolve"))
    }
    pub fn empty_rest_cancel(&self) -> bool {
        self.rm.phase()==Phase::RestSite && self.rm.deck_select_cancelable()
    }
}
