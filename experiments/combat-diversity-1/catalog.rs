//! Static character ownership lookup on the same native source revision.
fn main() {
    use sts2_core::{cards::CardId, GameVersion};
    use sts2_content::cards::spec_index::character_for_card_id;
    sts2_content::cards::dispatch::ensure_installed();
    for id in CardId::all_for(GameVersion::V0_113_0) {
        println!("{id:?} {}",character_for_card_id(id)
            .map(|x|format!("{x:?}")).unwrap_or_else(||"Unassigned".into()));
    }
}
