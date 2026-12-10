"""Materialize only the continuation and transport overlay on the pinned EK source."""
from argparse import ArgumentParser
from pathlib import Path
import shutil

from state import ASSET, FLOOR, HERE, ROOT, now, open_pin, pin, read, save
from build21 import compile_native

BINARY = "rep_tp4_pool"


def once(text, before, after):
    assert text.count(before) == 1, before
    return text.replace(before, after)


def collector(text):
    text = text.replace(".1.borrow_mut()", ".1.lock().unwrap()").replace("&Policy", "&Policy<'_>")
    text = once(text, '''let pred=if let Some(pol)=other{pol.1.lock().unwrap().run_phase(&p,&g,!combat,temp,job["audit_menu"]==true || job["detail"]==true)}else{net.1.lock().unwrap().run_phase(&p,&g,!combat,temp,job["audit_menu"]==true || job["detail"]==true)};''',
                '''let raw=job["audit_menu"]==true || job["detail"]==true;
            let pred=if let Some(pol)=other { tp4_main_actor(pol,&p,&g,!combat,temp,raw) }
                else { tp4_main_actor(net,&p,&g,!combat,temp,raw) };''')
    text = once(text, "    let report = collect_batch(a, f, r, net, jobs, outside_net, None, &mut file);",
                "    let report = super::transport::block_unpooled(collect_batch(a, f, r, net, jobs, outside_net, None, &mut file, None));")
    text = once(text, "fn collect_batch(a:", "async fn collect_batch(a:")
    text = once(text, "live: Option<(&Driver, View<'_>)>, file: &mut impl Write)",
                "live: Option<(&Driver, View<'_>)>, file: &mut (impl Write + Send), exchange: Option<&Exchange>)")
    text = once(text, '''                println!("{}",json!({"states":eligible,"cards":ledger.cards,"maps":ledger.maps}));
                std::io::stdout().flush().unwrap();
                let mut line=String::new();std::io::stdin().read_line(&mut line).unwrap();''',
                '''                let line=ask(exchange,json!({"states":eligible,"cards":ledger.cards,"maps":ledger.maps}).to_string()).await;''')
    text = once(text, '''                println!("{}",json!({"ov_menu":{"public":public,"nodes":v.map,
                    "decision":ov_decision,"step":steps}}));
                std::io::stdout().flush().unwrap();
                let mut line=String::new();
                std::io::stdin().read_line(&mut line).unwrap();''',
                '''                let line=ask(exchange,json!({"ov_menu":{"public":public,"nodes":v.map,
                    "decision":ov_decision,"step":steps}}).to_string()).await;''')
    text = once(text, 'encounter.map(|e|e.1),&tape);', 'encounter.map(|e|e.1),&tape,exchange).await;')
    text = once(text, '''                    println!("{}",json!({"chance_key_request":steps}));
                    std::io::stdout().flush().unwrap();
                    let mut line=String::new();
                    std::io::stdin().read_line(&mut line).unwrap();''',
                '''                    let line=ask(exchange,json!({"chance_key_request":steps}).to_string()).await;''')
    text = once(text, 'cache_samples(a,f,r,net,job,&d,v,baseline,&keys);',
                'cache_samples(a,f,r,net,job,&d,v,baseline,&keys,exchange).await;')
    text = once(text, '''                println!("{}",wire);std::io::stdout().flush().unwrap();
                profile.query_write_ns+=writetime.elapsed().as_nanos() as u64;
                let mut line=String::new();std::io::stdin().read_line(&mut line).unwrap();''',
                '''                let line=ask(exchange,wire).await;
                profile.query_write_ns+=writetime.elapsed().as_nanos() as u64;''')
    text = once(text, 'fn cache_samples(', 'async fn cache_samples(')
    text = once(text, 'root:&Driver, public:View<\'_>, actor:usize, keys:&[u64]) -> Vec<Value>',
                'root:&Driver, public:View<\'_>, actor:usize, keys:&[u64], exchange: Option<&Exchange>) -> Vec<Value>')
    text = once(text, 'let results=collect_batch(a,f,r,net,&batch,None,Some((root,public)),&mut std::io::sink());',
                'let results=Box::pin(collect_batch(a,f,r,net,&batch,None,Some((root,public)),&mut std::io::sink(),exchange)).await;')
    text = once(text, 'fn first_action_request(', 'async fn first_action_request(')
    text = once(text, 'room: Option<&str>, run_tape: &[usize],',
                'room: Option<&str>, run_tape: &[usize], exchange: Option<&Exchange>,')
    start = text.index('    let send = |message: &Value| {')
    end = text.index('    if config.is_null()', start)
    text = text[:start] + '''    let line = ask(exchange,request.to_string()).await;
    let config: Value = serde_json::from_str(line.trim()).expect("first-action reply");
''' + text[end:]
    text = once(text, '''    let samples: Vec<_> = actions.iter().map(|&first| {
        json!({"action":first, "rows":cache_samples(a,f,r,net,job,root,public,first,&keys)})
    }).collect();
    let response = send(&json!({"first_quotes":samples}));''', '''    let mut samples = Vec::with_capacity(actions.len());
    for &first in &actions {
        let rows=cache_samples(a,f,r,net,job,root,public,first,&keys,exchange).await;
        samples.push(json!({"action":first,"rows":rows}));
    }
    let line=ask(exchange,json!({"first_quotes":samples}).to_string()).await;
    let response: Value=serde_json::from_str(line.trim()).expect("first-action quote reply");''')
    assert 'std::io::stdin' not in text
    return text + '''
use super::transport::{ask, Exchange};
include!("tp4_locals.rs");

pub(super) async fn pooled(a: &Assets, f: &Features, rules: &Rules, policy: &Policy<'_>,
                          job: Value, outside: Option<&Net>, exchange: &Exchange) -> Value {
    assert!(job["sample"] != true && !job["act2_replay"].is_array() && job["future_replay"] != true,
            "pool is the read-only research collector");
    let outside = if job["task"]=="A" && job["local"]==true { outside } else { None };
    let jobs=Value::Array(vec![job]);
    let mut result=collect_batch(a,f,rules,policy,&jobs,outside,None,&mut std::io::sink(),Some(exchange)).await;
    assert_eq!(result.len(),1,"pool expects a single physical battle or run per slot");
    result.pop().unwrap()
}
'''


def entry(text):
    text = once(text, "use std::cell::RefCell;", "use std::sync::Mutex;\nmod transport;\nmod pool;")
    text = once(text, "RefCell<Session<'a>>", "Mutex<Session<'a>>")
    text = once(text, "RefCell::new(Session::new(net))", "Mutex::new(Session::new(net))")
    text = text.replace(".1.borrow_mut()", ".1.lock().unwrap()").replace(".1.borrow()", ".1.lock().unwrap()")
    text = once(text, '"stream"|"collect"', '"stream"|"collect"|"pool"')
    return once(text, '    if args[1] == "collect" || args[1] == "stream" {', '''    if args[1] == "pool" {
        let old_hook=std::panic::take_hook();
        std::panic::set_hook(Box::new(move |info| { old_hook(info); std::process::exit(2); }));
        let net=Net::load(work,&f,&r);
        let outside=std::env::var_os("REP6B_OUTSIDE").map(|p| Net::load(Path::new(&p),&f,&r));
        pool::serve(&a,&f,&r,&net,outside.as_ref(),args[4].parse().unwrap(),args[5].parse().unwrap(),
                    args.get(6).map(|handles|pool::inherited(handles))).unwrap();
        return;
    }
    if args[1] == "collect" || args[1] == "stream" {''')


def rewrite(path, function):
    path.write_bytes(function(path.read_text(encoding="utf-8")).encode())


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("name")
    cli.add_argument("--target", default="cargo-target")
    args = cli.parse_args()
    for value in (args.name, args.target):
        assert value.isascii() and value.replace("-", "").isalnum()
    assert shutil.disk_usage(ASSET).free >= FLOOR + 5_000_000_000
    study = read(ROOT / "study.json")
    manifest = open_pin(study["ek_manifest"])
    source_refs = read(manifest)["source"]
    for ref in source_refs:
        open_pin(ref)
    out = ROOT / args.name
    out.mkdir(exist_ok=False)
    save(out / "build-start.json", dict(time=now().isoformat(), source=study["ek_manifest"], target=args.target))
    dest = out / "source"
    shutil.copytree(manifest.parent / "source", dest)
    rewrite(dest / "Cargo.toml", lambda text: once(text, 'name="rep_tp2_o96_build_v3b"', f'name="{BINARY}"'))
    bins = dest / "src/bin"
    rewrite(bins / "rep4a1.rs", entry)
    rewrite(bins / "collect.rs", collector)
    for name in ("pool.rs", "transport.rs"):
        shutil.copyfile(HERE / "native" / name, bins / name)
    shutil.copyfile(HERE / "native/battle_local.rs", bins / "tp4_locals.rs")
    rewrite(dest / "src/perf21_clock.rs", lambda text: text + "\n" + (HERE/"native/meters.rs").read_text(encoding="utf-8"))
    path = compile_native(dest / "Cargo.toml", BINARY, 4, ROOT / args.target)
    binary = out / (BINARY + ".exe")
    shutil.copyfile(path, binary)
    save(out/"artifact.json",dict(binary=pin(binary), parent=study["ek_manifest"], finished=now().isoformat(),
                                  source=[pin(p) for p in sorted(dest.rglob("*")) if p.is_file()]))


if __name__ == "__main__":
    main()
