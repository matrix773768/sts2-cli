use std::{env, fs, path::PathBuf};
fn source(path: &str) -> String {
    println!("cargo:rerun-if-changed={path}");
    fs::read_to_string(path).unwrap().replace("\r\n", "\n")
}
fn part<'a>(s: &'a str, a: &str, b: &str) -> &'a str {
    let r = &s[s.find(a).expect(a)..];
    &r[..r.find(b).expect(b)]
}
fn main() {
    let out = PathBuf::from(env::var("OUT_DIR").unwrap());
    let main = source("../combat-solve-8/driver/src/main.rs");
    let roll = source("../combat-solve-8/driver/src/roll.rs");
    let tail = source("../combat-tail-lab/src/main.rs");
    let exact = source("../combat-solve-9/src/exact.rs");
    let wire = format!(
        "{}\n{}\n{}",
        part(&main, "// Small keys", "impl Front {"),
        part(&main, "type Result5", "fn query("),
        part(&tail, "fn advance(", "#[derive(Clone)]\nstruct Node")
    );
    fs::write(out.join("wire.rs"), wire).unwrap();
    let core = format!(
        "{}\n}}\n{}",
        part(&roll, "use super::*;", "    fn improve("),
        part(&exact, "fn boundary(", "struct Forest")
    );
    fs::write(out.join("proposals.rs"), core).unwrap();
}
