"""Extend the L0.1 importer only inside a freshly prepared build."""
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
build = Path(sys.argv[1]).resolve()
src = (build / "spire-engine/src/bin/synthetic.rs").read_text()
def replace(old, new):
    global src
    assert src.count(old) == 1
    src = src.replace(old, new)

replace('mp.push(&c.id);', 'return Err(format!("multiplayer {}", c.id));')
replace('let mut mp = vec![];', 'let mp: Vec<String> = vec![];')
replace('let mut count = 0;', '''let initial = sts2_core::PersistentBaseline::of(&st);
    let record_c = std::env::var_os("D1_CAPTURE_C").is_some();
    let mut c_packet = Value::Null;
    let mut count = 0;''')
replace('match sts2_core::apply(&mut st, legal[ix].clone()) {', '''let action = legal[ix].clone();
        let outcome = if record_c && c_packet.is_null() {
            let (result, boundary) = sts2_core::combat_loop::engine_step(&mut st, action);
            if let Some((n, side)) = boundary {
                c_packet = json!({"board":l01_board(&st),"boundary":[n,side],"initial":opening,"run":run});
                sts2_core::combat_loop::engine_resume_draw(&mut st,n,side)
            } else {result}
        } else {sts2_core::apply(&mut st, action)};
        match outcome {''')
replace('"deck":deck,"trace":events', '''"deck":deck,"c":c_packet,"opening_hand":opening.hand.iter().map(|c|(&c.kind,c.level)).collect::<Vec<_>>(),
        "end_gold":end.gold,"end_potions":end.potions,"end_relics":end.relics,
        "scaled_stat_delta":sts2_core::PersistentBaseline::of(&st).scaled_stat_total-initial.scaled_stat_total,
        "trace":events''')
(build / "spire-engine/src/bin/d1.rs").write_text(src)
