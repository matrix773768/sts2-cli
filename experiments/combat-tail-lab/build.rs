// Import the frozen wire codec, proposals and checked subsolution in private modules.
// The build writes ONLY to Cargo's OUT_DIR and does not patch the parent sources.
use std::{env, fs, path::PathBuf};
fn source(name: &str) -> String {
    let path = format!("../combat-solve-8/driver/src/{name}.rs");
    println!("cargo:rerun-if-changed={path}");
    fs::read_to_string(path).unwrap().replace("\r\n", "\n")
}
fn main() {
    let out = PathBuf::from(env::var("OUT_DIR").unwrap());
    let main = source("main");
    let codec = &main[main.find("type Result5").unwrap()..main.find("fn query(").unwrap()];
    let front = &main[main.find("// Small keys").unwrap()..main.find("impl Front {").unwrap()];
    fs::write(out.join("wire.rs"), format!("{front}{codec}")).unwrap();
    let tight = source("tight");
    fs::write(
        out.join("grow.rs"),
        &tight[tight.find("use super::*;").unwrap()..tight.find("pub(super) fn run").unwrap()],
    )
    .unwrap();
    let roll = source("roll");
    fs::write(
        out.join("offer.rs"),
        &roll[roll.find("use super::*;").unwrap()..],
    )
    .unwrap();
}
