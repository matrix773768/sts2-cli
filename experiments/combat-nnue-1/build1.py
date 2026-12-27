"""Link the frozen SOLVE-10 proposal and search, specializing only the experiment in OUT."""

from env1 import *
import subprocess

TOOL = REPO.parent / "infra3a-tools/build-rustup/toolchains/stable-x86_64-pc-windows-gnu"
fromdir = HERE.parent
ten = fromdir / "combat-solve-10/src"
eng = REPO / "engine/combat-math-engine/src"


def replace(s, a, b, n=1):
    assert s.count(a) == n, (a, s.count(a))
    return s.replace(a, b)


def part(s, a, b):
    return s[s.index(a) : s.index(b, s.index(a))]


def source():
    src = lambda p: p.read_text(encoding="utf8")
    main = src(fromdir / "combat-solve-8/driver/src/main.rs")
    root = part(main, "// Small keys", "impl Front {") + part(main, "type Result5", "fn query(")
    root += part(
        src(fromdir / "combat-tail-lab/src/main.rs"), "fn advance(", "#[derive(Clone)]\nstruct Node"
    )
    root = replace(root, "struct Front {", "struct Front { carry: solver::Carry,")
    # Per-edge costs are in the actual DFS, before win, disposal or dominance tests.
    core = part(
        src(fromdir / "combat-solve-8/driver/src/roll.rs"), "use super::*;", "struct Trial<"
    )
    core = replace(core, "len: u8, paid: u32) {", "len: u8, paid: u32, carry:Carry) {")
    core = replace(
        core,
        "let spent = paid + m.cost",
        "let child=edge(carry,&s,&m.state);\n            let spent = paid + m.cost",
    )
    core = replace(core, "let f = Front {", "let f = Front { carry:child,")
    core = replace(
        core,
        "self.visit(m.state, word, len + 1, spent)",
        "self.visit(m.state, word, len + 1, spent, child)",
    )
    core = replace(core, "self.visit(s, 0, 0, 0)", "self.visit(s, 0, 0, 0, seed_mem(&s))")
    exact = part(src(fromdir / "combat-solve-9/src/exact.rs"), "fn boundary(", "fn validate9(")
    exact = replace(exact, "let mut t = s;", "let mut t = s; let mut mem=seed_mem(&s);")
    exact = replace(exact, "t = m.state;", "mem=edge(mem,&t,&m.state); t = m.state;")
    exact = replace(exact, "return Front {", "return Front {carry:mem,")
    menu = src(ten / "menu.rs")
    menu = replace(menu, "let (s, path, len, spent) =", "let (s, path, len, spent, carry) =")
    menu = replace(
        menu, "(self.s, 0u128, 0u8, 0u32)", "(self.s, 0u128, 0u8, 0u32,seed_mem(&self.s))"
    )
    menu = replace(
        menu, "(f.m.state, f.path, f.len, f.spent)", "(f.m.state, f.path, f.len, f.spent, f.carry)"
    )
    menu = replace(menu, "let f = Front {", "let f = Front {carry:edge(carry,&s,&m.state),")
    feats = src(ten / "features.rs").split("pub(super) fn synthetic(")[0].replace("Net", "Legacy")
    search = src(ten / "search.rs").split('include!("exact10.rs");')[1]
    search = replace(
        search,
        "let v = features(self.p.game, f.m);\n        let y = self.net.estimate(&v);",
        "let y=self.net.bill(self.p.game,f); assert!(y>=0);",
    )
    search = replace(search, "if total >= v.0 {", "if self.net.prune && total >= v.0 {")
    search = replace(search, "if v.0 == 0 {", "if self.net.prune && v.0 == 0 {")
    search = replace(
        search,
        "self.stats.net_calls += 1;",
        'if self.net.check {println!("R {} {y}",f.spent);}\n        self.stats.net_calls += 1;',
    )
    search = replace(search, "pub(super) fn run(", "fn run(")
    search = replace(
        search, "let f = Front {", "let f = Front {carry:edge(seed_mem(&s),&s,&m.state),"
    )
    search = replace(
        search, part(search, '    if cmd == "exact" {', "    let cfg = Params::read(x);"), ""
    )
    search = replace(
        search,
        "    summary(&t, s, &z, change, decisions)",
        "    if net.check { check_decisions(&t); }\n    summary(&t, s, &z, change, decisions)",
    )
    original = src(ten / "main.rs")
    header = original.split("include!")[0]
    local = lambda name: src(HERE / f"src/{name}.rs").replace("//!", "//")
    return "\n".join(
        [
            header,
            "mod value {",
            local("value"),
            "}",
            root,
            "mod solver {",
            core,
            exact,
            feats,
            menu,
            local("memory"),
            search,
            local("sim"),
            local("driver"),
            "}",
            "fn main(){solver::execute()}",
        ]
    )


def compile_one(d, name, args):
    linker = (
        TOOL / "lib/rustlib/x86_64-pc-windows-gnu/bin/self-contained/x86_64-w64-mingw32-gcc.exe"
    )
    env = dict(
        os.environ,
        PATH=str(TOOL / "bin") + os.pathsep + os.environ["PATH"],
        TEMP=str(d),
        TMP=str(d),
    )
    cmd = [
        TOOL / "bin/rustc.exe",
        "--edition=2021",
        "-O",
        "-C",
        "overflow-checks=on",
        "-C",
        "target-cpu=native",
        "-C",
        f"linker={linker}",
        *args,
    ]
    p = subprocess.run(cmd, cwd=d, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    write(d / (name + ".log"), p.stdout)
    if p.returncode:
        print(p.stdout.decode(errors="replace")[:2300])
        p.check_returncode()


if __name__ == "__main__":
    guard()
    d = OUT / sys.argv[1]
    d.mkdir(exist_ok=False)
    write(d / "experiment.rs", source().encode())
    compile_one(
        d,
        "library",
        [
            "--crate-type=rlib",
            "--crate-name",
            "combat_math_engine",
            "--cfg",
            'feature="meter"',
            eng / "lib.rs",
        ],
    )
    for mode in sys.argv[2:]:
        assert mode in ["full", "lazy", "eager", "snapshot"]
        compile_one(
            d,
            mode,
            [
                "--cfg",
                mode,
                "--extern",
                "combat_math_engine=libcombat_math_engine.rlib",
                "experiment.rs",
                "-o",
                mode + ".exe",
            ],
        )
        print(mode, pin(d / (mode + ".exe")), flush=True)
