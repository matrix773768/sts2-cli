"""Build a stream-only speculative-order replay diagnostic from the sealed Q8 source."""
from pathlib import Path
import os
import shutil
import sys
from common import Archive, EXTERNAL, HERE, TP8, check_disk, sha, write
sys.path.insert(0,str(HERE.with_name("throughput-8")))
from tp8_build import compile_native, once, open_pin, pin


def main():
    home=Path(os.environ["TP_FINAL_HOME"])
    check_disk()
    used=sum(p.stat().st_size for p in EXTERNAL.rglob("*") if p.is_file())
    assert used+500_000_000<1_000_000_000
    root=TP8/"native-q8-final"
    frozen=Archive().get(root/"artifact.json")
    open_pin(frozen["binary"])
    for ref in frozen["source"]:
        open_pin(ref)
    source=home/"source"
    shutil.copytree(root/"source",source)
    main=source/"src/bin/collect.rs"
    rust=main.read_text(encoding="utf8")
    rust=once(rust,'#[path="tp8_search.rs"] mod tp8;', '#[path="tp8_search.rs"] mod tp8;\n#[path="rank_tape.rs"] mod rank_tape;')
    rust=once(rust,"        let mut pending:Vec<(Driver",'''        if !job["final_order_tape"].is_null() {
            assert!(exchange.is_none() && job["task"]=="A" && job["outer_query"].is_object());
            rank_tape::begin(&job["final_order_tape"]);
        }
        let mut pending:Vec<(Driver''')
    rust=once(rust,'        let episode=report.last_mut().unwrap();','''        let episode=report.last_mut().unwrap();
        if !job["final_order_tape"].is_null() { episode["final_orders"]=rank_tape::finish(); }''')
    rust=once(rust,'    perf21::count("actor_calls", 1);','''    let count=v.menu.len();
    let masked=v.masked;
    if let Some(order)=rank_tape::next(count,masked) { return order; }
    perf21::count("actor_calls", 1);''')
    rust=once(rust,'    all_ranked(v,&ranked_actions(&p,&logits))','''    let order=all_ranked(v,&ranked_actions(&p,&logits));
    rank_tape::record(count,masked,&order);
    order''')
    main.write_bytes(rust.encode())
    shutil.copyfile(HERE/"rank_tape.rs",main.with_name("rank_tape.rs"))
    cargo=source/"Cargo.toml"
    cargo.write_bytes(once(cargo.read_text(encoding="utf8"),'name="rep_tp8_pool"','name="rep_final_diag"').encode())
    built=compile_native(cargo,"rep_final_diag",4,home/"target")
    dest=home/built.name
    shutil.copyfile(built,dest)
    write(home/"binary.json",dict(binary=pin(dest),source=pin(main),parent=pin(root/"artifact.json"),
        payload_sha256=sha((HERE/"rank_tape.rs").read_bytes())))


if __name__=="__main__":
    main()
