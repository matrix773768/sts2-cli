"""Build alongside the immutable REP-12A engine with separately switchable search contracts."""

import shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "CombatValue"))
from build_search import compile_engine
from build import ASSETS, replace

SOURCE = ASSETS / "engine-builds/rep12a-search2-v1"
DEST = ASSETS / "engine-builds/rep12a1-v1"


def default_admission(s):
    if "let normalized;" in s:
        return s
    marker = "    for job in jobs.as_array().unwrap() {"
    return replace(
        s,
        marker,
        marker
        + """
        // The historical admission contract is available only by explicit opt-out.
        let normalized;
        let job = if job["search"] == true && job.get("open").is_none() {
            normalized = {
                let mut request = job.clone();
                request["open"] = json!(true);
                request
            };
            &normalized
        } else { job };
""",
    )


def build(destination=DEST):
    if destination.exists():
        raise FileExistsError(f"choose a fresh build name: {destination}")
    for folder in ("simulation", "engine"):
        shutil.copytree(SOURCE / folder, destination / folder, dirs_exist_ok=True)
    engine = destination / "engine"
    core = destination / "simulation/crates/sts2-core/src"
    p = engine / "Cargo.toml"
    p.write_text(
        p.read_text()
        .replace(SOURCE.as_posix(), destination.as_posix())
        .replace('name="rep12a_search"', 'name="rep12a1"')
    )
    p = core / "lib.rs"
    s = p.read_text().replace(
        "if n>0 { rep12_random_barrier(); }",
        "if n>0 && !REP12_OPEN.with(|v|v.get()) { rep12_random_barrier(); }",
    )
    p.write_text(
        s
        + """
thread_local! {
    pub static REP12_OPEN:std::cell::Cell<bool>=const{std::cell::Cell::new(false)};
    pub static REP12_KNOWN:std::cell::Cell<usize>=const{std::cell::Cell::new(0)};
}
#[derive(Debug)] pub struct OpenSettled(pub i32);
"""
    )
    p = core / "cards.rs"
    s = p.read_text()
    p.write_text(
        replace(
            s,
            "-> CardUid { crate::rep12_random_barrier();",
            """-> CardUid {
        if crate::REP12_OPEN.with(|v|v.get()) {
            if !player.deferred_draw_order {crate::rep12_random_barrier();}
            let pinned=player.pinned_top.iter().any(|c|player.draw.contains(c));
            let bottom=player.pinned_bottom.iter().filter(|c|player.draw.contains(c)).count();
            if !pinned && player.draw.len().saturating_sub(bottom)>1 {std::panic::resume_unwind(Box::new("rep12-draw"));}
            crate::REP12_KNOWN.with(|c|c.set(c.get()+1));
        }else{crate::rep12_random_barrier();}
""",
        )
    )
    p = core / "dotnet_rng.rs"
    sig = "fn next_int_untraced(&mut self, low: i32, high: i32) -> i32 {"
    p.write_text(
        replace(
            p.read_text(),
            sig,
            sig + " if low==high && crate::REP12_OPEN.with(|v|v.get()){return low}",
        )
    )
    p = core / "run_manager.rs"
    sig = "        // NOTE: the post-combat victory heal"
    p.write_text(
        replace(
            p.read_text(),
            sig,
            """        if crate::REP12_OPEN.with(|v|v.get()){
            std::panic::resume_unwind(Box::new(crate::OpenSettled(self.run_state.current_hp)));
        }
"""
            + sig,
        )
    )
    p = engine / "src/bin/collect.rs"
    s = p.read_text()
    i = s.index('        if job["search"]==true && combat')
    j = s.index("        if record {", i)
    s = s[:i] + (HERE / "dispatch.rs").read_text() + s[j:]
    s = replace(
        s,
        "            assert_eq!(p.actions[idx][2], native as i32);",
        '            if job["open"]!=true {assert_eq!(p.actions[idx][2], native as i32);}',
    )
    s = replace(
        s,
        'p.actions.iter().position(|a|a[2] as i64==force).expect("specified physical alternative is unavailable")',
        'p.actions.iter().position(|a|a[2] as i64==force).unwrap_or_else(||{assert!(job["open"]==true && job["eval"]==true);idx})',
    )
    # An evaluation-only forced prefix may choose a legal verb the actor pruned.
    s = s.replace(
        "if !simple(b,v.menu[native]) || b.choice.is_some(){break}",
        "if !simple(b,v.menu[native]) || b.choice.is_some(){LEGACY.with(|c|c.borrow_mut()[0]+=1);break}",
    )
    s = s.replace(
        "if draw_belief!=(&after.bag,&after.top,&after.bottom){break}",
        "if draw_belief!=(&after.bag,&after.top,&after.bottom){LEGACY.with(|c|c.borrow_mut()[1]+=1);break}",
    )
    s = s.replace(
        "                    frame=next;",
        "                    if depth==7{LEGACY.with(|c|c.borrow_mut()[2]+=1);} frame=next;",
    )
    s = s.replace("Ok(Err(_))=>break", "Ok(Err(_))=>{LEGACY.with(|c|c.borrow_mut()[3]+=1);break}")
    p.write_text(
        s
        + "\nthread_local!{static LEGACY:std::cell::RefCell<[usize;4]>=const{std::cell::RefCell::new([0;4])};}\n"
        + (HERE / "open.rs").read_text()
    )
    # An old pin may survive after its card has moved out of draw. Only live
    # pins form the public C belief. Keep frozen actor observations intact.
    p.write_text(
        p.read_text()
        .replace("spire_engine::public::board(&s)", "spire_engine::public::boundary_board(&s)")
        .replace(
            "push(json!(spire_engine::public::board(s)))",
            "push(json!(spire_engine::public::boundary_board(s)))",
        )
    )
    p.write_text(default_admission(p.read_text()))
    p = engine / "src/public.rs"
    p.write_text(
        p.read_text()
        + """
pub fn boundary_board(s: &CombatState) -> Board {
    let mut b = board(s);
    let live = |pins: &[CardUid]| pins.iter().filter(|u| s.player.draw.contains(u))
        .map(|u| card(s, *u)).collect::<Vec<_>>();
    b.top = live(&s.player.pinned_top);
    b.bottom = live(&s.player.pinned_bottom);
    b
}
"""
    )
    compile_engine(destination, "rep12a1")


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else DEST.name
    if Path(name).name != name or name in (".", ".."):
        raise ValueError("use one build directory name")
    build(DEST.with_name(name))
