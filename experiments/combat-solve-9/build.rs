// Assemble only in the private target directory. No changes to the frozen packages.
use std::{env, fs, path::PathBuf};
fn read(name: &str) -> String {
    println!("cargo:rerun-if-changed={name}");
    fs::read_to_string(name).unwrap().replace("\r\n", "\n")
}
fn unique(s: String, a: &str, b: &str) -> String {
    assert_eq!(s.matches(a).count(), 1, "{a}");
    s.replacen(a, b, 1)
}
fn main() {
    let out = PathBuf::from(env::var("OUT_DIR").unwrap());
    let tail = |s: &str| read(&format!("../combat-tail-lab/src/{s}.rs"));
    let original = |s: &str| read(&format!("../combat-solve-8/driver/src/{s}.rs"));
    let driver = original("main");
    let wire = &driver[driver.find("type Result5").unwrap()..driver.find("fn query(").unwrap()];
    let front =
        &driver[driver.find("// Small keys").unwrap()..driver.find("impl Front {").unwrap()];
    fs::write(out.join("wire.rs"), format!("{front}{wire}")).unwrap();
    let tight = original("tight");
    fs::write(
        out.join("grow.rs"),
        &tight[tight.find("use super::*;").unwrap()..tight.find("pub(super) fn run").unwrap()],
    )
    .unwrap();
    let roll = original("roll");
    let mut offers = roll[roll.find("use super::*;").unwrap()..].to_owned();
    // Extra-sampling control changes only the first elimination time.
    offers = unique(
        offers,
        "\n                        24\n",
        "\n                        MINIMUM.with(|x|x.get())\n",
    );
    for name in ["exact", "online"] {
        offers.push_str(&read(&format!("src/{name}.rs")));
        offers.push('\n');
    }
    fs::write(out.join("offer.rs"), offers).unwrap();
    let base = tail("main");
    let mut core = base[..base.find("\nfn main()").unwrap()].to_owned();
    for part in ["cover", "symbol", "verify", "funds"] {
        let mut body = tail(part);
        if part == "funds" {
            // Preserve all pricing and proposal logic. Remove only the early success exit.
            body = unique(
                body,
                "while p.arena[root].upper > lower + TOL\n        && tried.len() < improve",
                "while tried.len() < improve",
            );
            body = unique(
                body,
                "let Some(o) = agenda",
                r#"
                trace_step(p,root,tried.len(),start);
                let Some(o) = agenda"#,
            );
            body = unique(
                body,
                "root = replace(p, root, o.at, k);",
                r#"
                println!("edit {} {} {} {} {} {} {}",tried.len(),root,o.at,k,
                    p.arena[o.at].upper,p.arena[k].upper,write_state(p.arena[k].s));
                root = replace(p, root, o.at, k);"#,
            );
            body = unique(
                body,
                "let floor =",
                "trace_step(p,root,tried.len(),start);\nlet floor =",
            );
        }
        core = unique(
            core,
            &format!("mod {part};"),
            &format!("mod {part} {{\n{body}\n}}"),
        );
    }
    fs::write(out.join("core.rs"), core).unwrap();
}
