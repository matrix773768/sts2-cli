// Static solo combat-generation catalog. No RNG, current save or run state.
use sts2_content::cards::pool_order::{Pool,combat_pool};
use sts2_core::potions::CharacterId;
use sts2_core::GameVersion;
fn main(){
    for (label,pool) in [("red",Pool::Character(CharacterId::Ironclad)),("white",Pool::Colorless)]{
        let cards=combat_pool(pool,GameVersion::V0_113_0,false);
        for c in cards{
            println!("{label} {:?} {:?} {} {} {} {:?}",c.card_type,c.id,c.cost,c.base_damage,c.base_block,c.target_type)
        }
    }
}
