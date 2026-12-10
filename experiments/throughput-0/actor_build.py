"""Build one instrumentation-only copy of the certified Rank-1 collector."""
import shutil

from entry import output, ROOT, read, save, pin, open_pin
from build21 import compile_native, change

INSERT = r'''
            static COUNT: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);
            if let Some(path) = std::env::var_os("THROUGHPUT_ACTOR_FILE") {
                let i = COUNT.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
                if i < 17*384 && i%17==0 {
                    let kinds: Vec<_> = (0..n)
                        .map(|j|p.ids[if j==0 {0} else {p.ends[j-1] as usize}]).collect();
                    let form: Vec<_> = p.static_rows.iter()
                        .flat_map(|&j|self.static_proj[j as usize]).collect();
                    let row=serde_json::json!({
                        "id":i, "kind":kinds, "identity":input.id, "form":form,
                        "cat":cats.iter().flatten().copied().collect::<Vec<_>>(),
                        "num":input.num.iter().flatten().copied().collect::<Vec<_>>(),
                        "actions":p.actions, "y":logits, "packed_bytes":p.bytes()
                    });
                    use std::io::Write;
                    let mut f=std::fs::OpenOptions::new().create(true).append(true).open(path).unwrap();
                    serde_json::to_writer(&mut f,&row).unwrap();
                    f.write_all(b"\n").unwrap();
                }
            }
'''

def main():
    import sys
    from entry import ASSET
    plan=read(ROOT/"panel/panel.json")
    original=open_pin(plan["binary"])
    parent=original.parents[2]
    artifact=read(parent/"artifact.json")
    assert artifact["binary"]==plan["binary"]
    for ref in artifact["source"]:
        open_pin(ref)
    tree=output()/"source"
    shutil.copytree(parent/"source",tree)
    model=tree/"src/capacity/model.rs"
    before='        if ranks_only {\n            return (Prediction{logits,prob:vec![],values:[0.;2],aux:vec![]},x,ns);'
    after='        if ranks_only {\n'+INSERT+'\n            return (Prediction{logits,prob:vec![],values:[0.;2],aux:vec![]},x,ns);'
    model.write_bytes(change(model.read_text(encoding="utf8"),before,after).encode())
    cargo=tree/"Cargo.toml"
    name=original.stem
    exe=compile_native(cargo,name,4,output()/"target")
    save(output()/"artifact.json",dict(parent=pin(parent/"artifact.json"),binary=pin(exe),source=pin(model)))

if __name__=="__main__":
    main()
