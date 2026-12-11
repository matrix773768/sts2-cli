"""Materialize a small research overlay on the verified native P source."""
from argparse import ArgumentParser
import shutil
import sys

from tp6_config import ASSET, FLOOR, HERE, ROOT, open_pin, pin, read, save, now
sys.path.insert(0, str(HERE.with_name("throughput-4")))
from build import once, rewrite
from build21 import compile_native

BINARY = "rep_tp6_pool"


def collector(code):
    code = once(code, "#[path=\"tp2_actor_memo.rs\"] mod tp2_actor_memo;",
                """#[path="tp2_actor_memo.rs"] mod tp2_actor_memo;
#[path="tp6_actor.rs"] mod tp6_actor;
#[path="tp6_physical.rs"] mod tp6_physical;
#[path="tp6_condition.rs"] mod tp6_condition;""")
    code = once(code, "exchange: Option<&Exchange>)\n                 -> Vec<Value>",
                """exchange: Option<&Exchange>, mut worlds: Option<(&mut tp6_condition::Worlds<'_>, bool, bool)>)
                 -> Vec<Value>""")
    code = once(code, "&mut file, None));", "&mut file, None, None));")
    code = once(code, "&mut std::io::sink(),Some(exchange)).await;",
                "&mut std::io::sink(),Some(exchange),None).await;")
    code = once(code, "let (world, cloned, generated)=root.environment().paired_world_profile(sampled.unwrap());",
                """let (world, cloned, generated) = match worlds.as_mut() {
                Some((worlds, last, profile)) => worlds.checkout(root.environment(), sampled.unwrap(), *last, *profile),
                None => root.environment().paired_world_profile(sampled.unwrap()),
            };""")
    code = once(code, '        let outer_battle = job["outer_query"].is_object();',
                """        let outer_battle = job["outer_query"].is_object();
        let tp6_mode = if outer_battle && live.is_none() { tp6_actor::mode() } else { tp6_actor::Mode::Reference };
        let mut memo = tp6_mode.actor().then(tp6_actor::BattleMemo::default);
        let mut physical = (tp6_mode == tp6_actor::Mode::Audit).then(tp6_physical::Audit::default);""")
    code = once(code, "let out=open_plan(&d,a,f,r,net,&ranked,salt,job[\"transition_limit\"].as_u64().unwrap_or(32) as usize);",
                """if let Some(memo) = memo.as_mut() { memo.root(b.round); }
                if let Some(physical) = physical.as_mut() {
                    physical.root(d.environment(), v, steps, tape.last().copied());
                }
                let out=open_plan(&d,a,f,r,net,&ranked,salt,job["transition_limit"].as_u64().unwrap_or(32) as usize,
                                  memo.as_mut(),physical.as_mut());""")
    code = once(code, "if job[\"perf21_search\"]==true || tp2_options().profile { episode[\"perf21_search\"]=perf21::take(); }",
                """if job["perf21_search"]==true || tp2_options().profile {
            if let Some(memo) = memo.as_mut() {
                let _cost = Instant::now();
                memo.clear();
                perf21::external("tp6_memo_ns", _cost.elapsed().as_nanos() as u64);
            }
            episode["perf21_search"]=perf21::take();
        }""")
    code = once(code, "scratch:&mut Tp2Open)->Vec<usize>", "scratch:&mut Tp2Open, battle:Option<&mut tp6_actor::BattleMemo>)->Vec<usize>")
    code = once(code, "let logits=match &mut scratch.memo { Some(memo)=>memo.logits(p,&g,run),None=>run() };",
                """let logits = match battle {
        Some(memo) => memo.logits(p,&g,run),
        None => match &mut scratch.memo { Some(memo)=>memo.logits(p,&g,run),None=>run() },
    };""")
    code = once(code, "salt:u64,limit:usize)->OpenMenu{",
                """salt:u64,limit:usize,
             mut memo:Option<&mut tp6_actor::BattleMemo>, mut physical:Option<&mut tp6_physical::Audit>)->OpenMenu{""")
    code = once(code, "drop(bind); perf21::physical_root(branch.environment(),next);",
                """drop(bind); perf21::physical_root(branch.environment(),next);
            if let Some(audit) = physical.as_deref_mut() {
                audit.visit(branch.environment(), before.view(), next, &actions, limit - out.transitions);
            }""")
    code = once(code, "open_scores(after.view(),a,f,r,net,&mut actor)",
                "open_scores(after.view(),a,f,r,net,&mut actor,memo.as_deref_mut())")
    code = once(code, "    out\n}\n\n\n#[path=\"future.rs\"]",
                "    if let Some(audit) = physical { audit.endpoints(&out.choices); }\n    out\n}\n\n\n#[path=\"future.rs\"]")
    code = once(code, "keys:&[u64], exchange: Option<&Exchange>) -> Vec<Value>",
                """keys:&[u64], exchange: Option<&Exchange>, worlds: Option<(&mut tp6_condition::Worlds<'_>, bool, bool)>) -> Vec<Value>""")
    code = once(code, "Some((root,public)),&mut std::io::sink(),exchange)).await;",
                "Some((root,public)),&mut std::io::sink(),exchange,worlds)).await;")
    code = once(code, "v,baseline,&keys,exchange).await;", "v,baseline,&keys,exchange,None).await;")
    code = once(code, """    for &first in &actions {
        let rows=cache_samples(a,f,r,net,job,root,public,first,&keys,exchange).await;""",
                """    let mut worlds = (actions.len() > 1 && job["outer_query"].is_object() && tp6_actor::mode().conditions())
        .then(|| tp6_condition::Worlds::new(root.environment()));
    let profile = job["perf21_search"] == true;
    for (index, &first) in actions.iter().enumerate() {
        let reuse = worlds.as_mut().map(|state| (state, index + 1 == actions.len(), profile));
        let rows=cache_samples(a,f,r,net,job,root,public,first,&keys,exchange,reuse).await;""")
    return code


def trace_collect(code):
    code = once(code, '    let profile = job["perf21_search"] == true;',
                '''    let profile = job["perf21_search"] == true;
    if profile && super::tp6_trace::now() != 0 && keys.len() >= 2 {
        let mut worlds: Vec<_> = keys[..2].iter().map(|&key| Driver::from_environment(root.environment().paired_world(key))).collect();
        let first = worlds[0].observe();
        let second = worlds[1].observe();
        let same = |a: View, b: View| a.combat == b.combat && a.menu == b.menu
            && a.masked == b.masked && a.run.deck == b.run.deck;
        perf21::external("tp6_rng_pairs_checked", 1);
        if same(first.view(),second.view()) && !worlds[0].environment().tp6_physical_equal(worlds[1].environment()) {
            perf21::external("tp6_equal_public_distinct_rng", 1);
            assert!(!worlds[0].environment().tp6_condition_rng_equal(worlds[1].environment()));
            let packed = |view| {
                let sample = open_filtered(view, a, &mut Encoder::default(), true);
                let mut data = prepare(&sample, a, f);
                battle_local::forecast(&sample, &mut data, view);
                preview::add(&mut data, view);
                let graph = net.graph(&sample, &data, r);
                (data, graph)
            };
            let (ap, ag) = packed(first.view());
            let (bp, bg) = packed(second.view());
            assert!(tp2_equal_packed(&ap, &bp) && ag == bg);
            if same(public, first.view()) {
                let (root_p, root_g) = packed(public);
                assert!(tp2_equal_packed(&root_p, &ap) && root_g == ag);
                perf21::external("tp6_actual_condition_equal_actor_input", 1);
            }
        }
    }''')
    return code


def trace_transport(code):
    code = once(code, "    incoming: Option<String>,", "    incoming: Option<String>,\n    stamp: (i64, i64),")
    code = once(code, "pub fn question(&self) -> String", "pub fn question(&self) -> (String, (i64, i64))")
    code = once(code, 'pending.outgoing.take().expect("pending battle without a question")',
                '(pending.outgoing.take().expect("pending battle without a question"), pending.stamp)')
    code = once(code, "    let mut message = Some(message);",
                "    let request_ready = super::tp6_trace::now();\n    let mut message = Some(message);")
    return once(code, "            pending.outgoing = Some(message);",
                "            pending.outgoing = Some(message);\n            pending.stamp = (request_ready, super::tp6_trace::now());")


def trace_pool(code):
    code = once(code, "    Reply(u64, u32, String),", "    Reply(u64, u32, String, i64),")
    code = once(code, 'String::from_utf8(raw).map_err(|_| invalid("reply encoding"))?)),',
                'String::from_utf8(raw).map_err(|_| invalid("reply encoding"))?, super::tp6_trace::now())),')
    code = once(code, "    actor_logits: u64,", """    actor_logits: u64,
    #[serde(skip_serializing_if = "Vec::is_empty")]
    tp6_requests: Vec<super::tp6_trace::Lookup>,""")
    code = once(code, "        let start = Instant::now();", """        let start = Instant::now();
        if let Some(request) = battle.metrics.tp6_requests.last_mut() {
            assert!(request.resume_queued != 0 && request.resumed == 0);
            request.resumed = super::tp6_trace::now();
        }""")
    code = once(code, "                let question = battle.exchange.question();",
                """                let (question, (request_ready, queued)) = battle.exchange.question();
                if request_ready != 0 {
                    battle.metrics.tp6_requests.push(super::tp6_trace::Lookup {
                        sequence: battle.sequence, request_ready, queued, ..Default::default()
                    });
                }""")
    code = once(code, "Ok(Command::Reply(id, sequence, reply)))", "Ok(Command::Reply(id, sequence, reply, received)))")
    code = once(code, "let Some(battle) = waiting.remove(&id)", "let Some(mut battle) = waiting.remove(&id)")
    code = once(code, "                    battle.exchange.respond(reply);",
                """                    battle.exchange.respond(reply);
                    if let Some(request) = battle.metrics.tp6_requests.last_mut() {
                        request.reply_received = received;
                        request.resume_queued = super::tp6_trace::now();
                    }""")
    code = once(code, "Event::Suspended(worker, battle, question) =>", "Event::Suspended(worker, mut battle, question) =>")
    return once(code, "                        assert!(waiting.insert(id, battle).is_none());",
                """                        if let Some(request) = battle.metrics.tp6_requests.last_mut() {
                            request.send_start = super::tp6_trace::now();
                        }
                        assert!(waiting.insert(id, battle).is_none());""")


def extend_environment(code, trace):
    reference = code + """
impl Environment {
    // Engine combat/run equality includes the RNG objects. This is an
    // observational counter only, never an admission rule for transpositions.
    pub fn tp6_physical_equal(&self, other: &Self) -> bool {
        self.rm.combat == other.rm.combat && self.rm.run_state == other.rm.run_state
            && self.rm.phase() == other.rm.phase() && self.opening == other.opening
    }

    pub fn tp6_same_condition(&self, other: &Self) -> bool {
        self.tp6_physical_equal(other) && self.history == other.history && self.revision == other.revision
            && format!("{:?}", self.rm) == format!("{:?}", other.rm)
    }
}
"""
    if not trace:
        return reference
    return reference[:-2] + """
    pub fn tp6_condition_rng_equal(&self, other: &Self) -> bool {
        self.rm.combat.as_ref().unwrap().run_rng == other.rm.combat.as_ref().unwrap().run_rng
    }
}
"""


def extend_meters(code):
    return code + """
pub fn external(key: &'static str, value: u64) {
    COUNTS.with_borrow_mut(|c| c[key] = json!(c[key].as_u64().unwrap_or(0) + value));
}

pub fn external_maximum(key: &'static str, value: u64) {
    COUNTS.with_borrow_mut(|c| c[key] = json!(c[key].as_u64().unwrap_or(0).max(value)));
}

pub fn maximum(key: &'static str, value: u64) {
    if ACTIVE.get() { external_maximum(key, value); }
}
"""


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--name", default="native-v2")
    cli.add_argument("--trace", action="store_true")
    args = cli.parse_args()
    out = ROOT / args.name
    assert out.parent == ROOT and shutil.disk_usage(ASSET).free >= FLOOR + 3_000_000_000
    ref = read(ROOT / "study.json")["upstream"]["pool"]
    manifest = open_pin(ref)
    for source in read(manifest)["source"]:
        open_pin(source)
    out.mkdir(exist_ok=False)
    save(out / "build-start.json", dict(start=now().isoformat(), parent=ref))
    dest = out / "source"
    shutil.copytree(manifest.parent / "source", dest)
    rewrite(dest / "Cargo.toml", lambda value: once(value, 'name="rep_tp4_pool"', f'name="{BINARY}"'))
    src = dest / "src"
    rewrite(src / "bin/collect.rs", collector)
    rewrite(src / "environment.rs", lambda code: extend_environment(code, args.trace))
    rewrite(src / "perf21_clock.rs", extend_meters)
    for module in ("actor", "physical", "condition"):
        shutil.copyfile(HERE / f"{module}.rs", src / "bin" / f"tp6_{module}.rs")
    if args.trace:
        rewrite(src / "bin/collect.rs", trace_collect)
        rewrite(src / "bin/rep4a1.rs", lambda code: once(code, "mod transport;", "mod transport;\nmod tp6_trace;"))
        rewrite(src / "bin/transport.rs", trace_transport)
        rewrite(src / "bin/pool.rs", trace_pool)
        shutil.copyfile(HERE / "trace.rs", src / "bin/tp6_trace.rs")
    built = compile_native(dest / "Cargo.toml", BINARY, 4, ROOT / "cargo-target")
    binary = out / built.name
    shutil.copyfile(built, binary)
    save(out / "artifact.json", dict(binary=pin(binary), parent=ref, finished=now().isoformat(),
         source=[pin(file) for file in sorted(dest.rglob("*")) if file.is_file()]))


if __name__ == "__main__":
    main()
