"""Optional controlled challenges with the engine's own catalog, acquisition hooks
and pre-combat setup. Not used by frozen strategy or untouched donor replay."""
from build5 import *
import build5
def extra(src):
    patch(src)
    dest=src/'src/environment.rs'
    s=dest.read_text('utf8')
    s=replace_one(s,'let pool=generate_all_cards(Pool::Character(CharacterId::Ironclad),VER);\n        if let Some(xs)=q','let pool=sts2_core::cards::CardId::all_for(VER);\n        if let Some(xs)=q')
    s=replace_one(s,'let room=if q["elite"]', '''if let Some(xs)=q["potions"].as_array(){
            for x in xs{
                let id=*sts2_core::potions::PotionKind::ALL.iter().find(|v|format!("{v:?}")==x.as_str().unwrap()).unwrap();
                assert!(r.add_potion_to_belt(id));
            }
        }
        if let Some(xs)=q["relics"].as_array(){
            for x in xs{
                let id=*sts2_core::RelicId::all_for(VER).iter().find(|v|format!("{v:?}")==x.as_str().unwrap()).unwrap();
                r.grant_event_relic(id);
            }
        }
        let room=if q["elite"]''')
    dest.write_bytes(s.encode())
if __name__=='__main__':
    build5.patch=extra
    build(sys.argv[1])
