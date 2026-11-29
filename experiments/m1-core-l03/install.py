"""Install the research extension in an independent CoreL0/prepare.py build."""
import sys
from pathlib import Path
from shutil import copyfile

here = Path(__file__).resolve().parent
src = Path(sys.argv[1]) / "spire-engine/src"
copyfile(here / "natural.rs", src / "natural.rs")
copyfile(here / "posterior_tests.rs", src / "posterior_tests.rs")
with (src / "natural.rs").open("a") as f:
    f.write('\n#[cfg(test)]\n#[path="posterior_tests.rs"]\nmod posterior_tests;\n')
lib = src / "lib.rs"
if "pub mod natural;" not in lib.read_text():
    with lib.open("a") as f:
        f.write("\npub mod natural;\n")
runner = (here.parent / "m1-core-l02/runs.rs").read_text()
def insert(anchor, code):
    global runner
    assert runner.count(anchor) == 1
    runner = runner.replace(anchor, code + "\n" + anchor)

insert("    loop {", """    use spire_engine::natural::World;
    let search = mode == "v2";
    let mut posterior: Result<World,&str> = Err("outside");
    let mut previous = Value::Null;""")
runner = runner.replace('matches!(mode.as_str(), "g2" | "guide")','matches!(mode.as_str(), "g2" | "guide" | "v2")')
insert("        let packet =", """        if search {
            if let Some(b) = b {
                posterior = if fresh {World::opening(b,r)} else {posterior.and_then(|w|w.condition(&previous,b))};
            }
        }
        let support = posterior.as_ref().map(|w|w.exact).map_err(|s|*s);""")
runner = runner.replace('"probe":supports','"support":support,"probe":supports')
start = runner.index("            input\n")
finish = runner.index("\n        } else {", start)
runner = runner[:start] + """            let mut nodes: Vec<World> = vec![];
            loop {
                let line = input.next().expect("missing command").unwrap();
                if let Ok(index) = line.parse::<usize>() {break index;}
                let q: Value = serde_json::from_str(&line).unwrap();
                let node = if let Some(seed) = q["seed"].as_u64() {
                    posterior.as_ref().map(|p|p.sample(seed)).map_err(|s|*s)
                } else {
                    nodes.get(q["parent"].as_u64().unwrap() as usize).ok_or("parent").and_then(|p|p.step(&q["action"]))
                };
                let answer = node.map(|p|{
                    let mut packet=p.packet(r);packet["node"]=json!(nodes.len());nodes.push(p);packet
                });
                println!("{}",json!(answer));
                io::stdout().flush().unwrap();
            }""" + runner[finish:]
insert("        if let Err(e)", "        previous=bindings[index].clone();")
(src / "bin/l03.rs").write_text(runner)
# An optional public prefix restores a donor fight for independent paired combat.
insert("    let mode =", """    let prefix: Vec<usize> = a.get(5).map(|s|serde_json::from_str(s).unwrap()).unwrap_or_default();
    let isolated=a.len()>5;""")
insert("        let light =", """        if isolated && steps>prefix.len() && b.is_none(){println!("{}",json!({"battle_end":true,"end":end,"hp":r.hp}));break;}""")
runner=runner.replace('let control = mode','let control = steps>=prefix.len() && (mode').replace('&& b.is_some());','&& b.is_some()));',1)
insert("        let supports =", """        if steps<prefix.len(){selected=Some(prefix[steps]);}""")
runner=runner.replace("        if search {","        if search && steps>=prefix.len() {")
(src / "bin/roots03.rs").write_text(runner)

