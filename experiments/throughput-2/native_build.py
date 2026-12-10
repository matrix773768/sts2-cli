"""Build one isolated O96 laboratory from the certified THROUGHPUT-1 observer."""
from argparse import ArgumentParser
from datetime import datetime
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "experiments/throughput-1.1"))
from stability_entry import ASSET, TP1, open_pin, pin, read, save
from build21 import compile_native

ROOT = ASSET / "experiment-logs/throughput-2"


def swap(text, before, after):
    assert text.count(before) == 1, before
    return text.replace(before, after)


def actor(text):
    text = swap(text, "    independent: Row,", "    independent: Row,\n    tp2_kv: Option<Row>,")
    text = swap(text, "            independent: [0.; H],", "            independent: [0.; H],\n            tp2_kv: None,")
    text = swap(text, "                    slot.independent = project();", "                    slot.independent = project();\n                    slot.tp2_kv = None;")
    text = swap(text, '        let fast=|s:&mut Self|s.net.evaluate(p,g,Some(&mut s.slots),&mut s.messages,false,1.5,false,true).0.logits;\n        if !check {return fast(self)}', '''        let options = tp2_options();
        let fast = |s: &mut Self| {
            TP2_KV.set(options.kv);
            TP2_VECTOR.set(if !options.vector { 0 } else if options.shadow { 3 } else if options.operators { 2 } else { 1 });
            if options.operators { timing_start(true); }
            let result = s.net.evaluate(p,g,Some(&mut s.slots),&mut s.messages,false,1.5,false,true).0.logits;
            if options.operators { tp2_operator_receipt(); }
            TP2_KV.set(false);
            TP2_VECTOR.set(0);
            result
        };
        if options.shadow {
            let reference = self.net.evaluate(p,g,Some(&mut self.check_slots),&mut self.check_messages,false,1.5,false,true).0.logits;
            let result = fast(self);
            if !same_bits(&result,&reference) { tp2_first_difference("logits", (p,g,reference,result)); }
            crate::perf21_clock::count("tp2_logit_checked_calls", 1);
            crate::perf21_clock::count("tp2_logit_checked_values", result.len() as u64);
            return result;
        }
        if !check {return fast(self)}''')
    text = swap(text, "            m.prepare(entity,selected)", '''            if ranks_only && self.battle && !m.sigmoid && TP2_KV.get() {
                if let Some(slots) = reuse.as_mut() {
                    return m.tp2_cached_matrix(entity, slots);
                }
            }
            m.prepare(entity,selected)''')
    text = swap(text, "            return unsafe { self.vector(x) };", '''            let tp2 = if O == 64 { TP2_VECTOR.get() } else { 0 };
            if tp2 == 1 {
                return self.tp2_run64(x);
            }
            if tp2 > 1 {
                let _time = crate::perf21_clock::span("tp2_register64_ns");
                let result = self.tp2_run64(x);
                drop(_time);
                crate::perf21_clock::count("tp2_register64_calls", 1);
                if tp2 == 3 {
                    let reference = unsafe { self.vector(x) };
                    if !same_bits(&reference, &result) {
                        tp2_first_difference("register64", (I,O,x.to_vec(),reference.to_vec(),result.to_vec()));
                    }
                    crate::perf21_clock::count("tp2_register64_checked_values", O as u64);
                }
                return result;
            }
            return unsafe { self.vector(x) };''')
    return text + '\ninclude!("tp2_compute.rs");\n'


def collect(text):
    text = swap(text, 'perf21::set_active(job["perf21_search"]==true);',
                'perf21::set_active(job["perf21_search"]==true || tp2_options().profile);')
    text = swap(text, 'if job["perf21_search"]==true { episode["perf21_search"]=perf21::take(); }',
                'if job["perf21_search"]==true || tp2_options().profile { episode["perf21_search"]=perf21::take(); }')
    text = swap(text, '    let mut out=OpenMenu::default();', '    let mut out=OpenMenu::default();\n    let mut actor=Tp2Open::new();')
    text = swap(text, 'let order=open_scores(after.view(),a,f,r,net);', 'let order=open_scores(after.view(),a,f,r,net,&mut actor);')
    text = swap(text, '    let mut shell=Driver::from_environment(root.environment().search_copy(salt));', '''    let mut shell = if tp2_options().shared_map { root.tp2_shared_search_map(salt) }
                     else { Driver::from_environment(root.environment().search_copy(salt)) };''')
    text = swap(text, 'fn open_scores(v:View,a:&Assets,f:&Features,r:&Rules,net:&Policy)->Vec<usize>{\n    perf21::count("actor_calls", 1);\n    let encode=perf21::span("actor_encode_ns");\n    let mut encoder=Encoder::default();\n    let mut filtered=battle_local::local(encoder.encode(v,a),v,true);', '''
use spire_engine::capacity::model::{tp2_options,tp2_equal_packed,tp2_first_difference};
#[path="tp2_actor_memo.rs"] mod tp2_actor_memo;
struct Tp2Open {
    encoder: Encoder,
    packed: Packed,
    forecast: battle_local::ForecastScratch,
    memo: Option<tp2_actor_memo::ActorMemo>,
}
impl Tp2Open {
    fn new() -> Self {
        let options = tp2_options();
        Self {encoder:Encoder::default(),packed:Packed::default(),forecast:Default::default(),
              memo:options.memo.then(||tp2_actor_memo::ActorMemo::new(options.shadow))}
    }
}
fn open_filtered(v:View,a:&Assets,encoder:&mut Encoder,trim_context:bool)->Sample {
    let sample = if trim_context { encoder.tp2_open_encode(v,a) } else { encoder.encode(v,a) };
    let mut filtered=battle_local::local(sample,v,true);''')
    text = swap(text, '''    let local=filtered;
    let mut p=prepare(&local,a,f);battle_local::forecast(&local,&mut p,v);preview::add(&mut p,v);
    let g=net.graph(&local,&p,r);
    drop(encode);
    let logits={let _forward=perf21::span("actor_forward_ns");net.1.borrow_mut().open_logits(&p,&g)};''', '''    filtered
}
fn open_scores(v:View,a:&Assets,f:&Features,r:&Rules,net:&Policy, scratch:&mut Tp2Open)->Vec<usize>{
    perf21::count("actor_calls", 1);
    let encode=perf21::span("actor_encode_ns");
    let options=tp2_options();
    let allocated = options.operators.then(tp2_allocated);
    let mut reference_storage;
    let local;
    let p = if options.encode {
        local = open_filtered(v,a,&mut scratch.encoder,options.trim_context);
        spire_engine::entity_network::prepare::prepare_into(&mut scratch.packed,&local,a,f);
        scratch.forecast.encode(&local,&mut scratch.packed,v);
        preview::add(&mut scratch.packed,v);
        if options.shadow {
            let reference_local=open_filtered(v,a,&mut Encoder::default(),false);
            let mut reference=prepare(&reference_local,a,f);
            battle_local::forecast(&reference_local,&mut reference,v);
            preview::add(&mut reference,v);
            if !tp2_equal_packed(&reference,&scratch.packed) {
                tp2_first_difference("packed",(&reference,&scratch.packed));
            }
            perf21::count("tp2_packed_checked_calls",1);
        }
        &scratch.packed
    } else {
        local=open_filtered(v,a,&mut Encoder::default(),options.trim_context);
        reference_storage=prepare(&local,a,f);
        battle_local::forecast(&local,&mut reference_storage,v);
        preview::add(&mut reference_storage,v);
        if options.trim_context && options.shadow {
            let reference_local=open_filtered(v,a,&mut Encoder::default(),false);
            let mut reference=prepare(&reference_local,a,f);
            battle_local::forecast(&reference_local,&mut reference,v);
            preview::add(&mut reference,v);
            if !tp2_equal_packed(&reference,&reference_storage) {
                tp2_first_difference("packed_context",(&reference,&reference_storage));
            }
            perf21::count("tp2_packed_checked_calls",1);
        }
        &reference_storage
    };
    let g=net.graph(&local,p,r);
    drop(encode);
    if let Some(before) = allocated { tp2_alloc_delta(before,"tp2_encoding_allocs","tp2_encoding_alloc_bytes"); }
    let run=|| {
        perf21::count("tp2_forward_calls",1);
        let _forward=perf21::span("actor_forward_ns");
        let before = options.operators.then(tp2_allocated);
        let result = net.1.borrow_mut().open_logits(p,&g);
        drop(_forward);
        if let Some(before) = before { tp2_alloc_delta(before,"tp2_forward_allocs","tp2_forward_alloc_bytes"); }
        result
    };
    let logits=match &mut scratch.memo { Some(memo)=>memo.logits(p,&g,run),None=>run() };''')
    return text+'''
fn tp2_allocated() -> [usize;2] {
    use std::sync::atomic::Ordering::Relaxed;
    [crate::CALLS.load(Relaxed),crate::BYTES.load(Relaxed)]
}
fn tp2_alloc_delta(before:[usize;2], calls:&'static str, bytes:&'static str) {
    let after=tp2_allocated();
    perf21::count(calls,after[0].saturating_sub(before[0]) as u64);
    perf21::count(bytes,after[1].saturating_sub(before[1]) as u64);
}
'''


def encoder(text):
    text=swap(text, "        self.sample.clear();", """        self.prepare_with_context(v,assets,true)
    }
    fn prepare_with_context<'a>(&'a mut self, v: View<'a>, assets: &Assets, run_context: bool) -> Prepared<'a> {
        self.sample.clear();""")
    text=swap(text,"Writer { e: self, a: assets }.state(v);","Writer { e: self, a: assets }.state(v,run_context);")
    text=swap(text,"    pub(super) fn find(&self, z: Z, i: usize) -> i32 {", """    pub fn tp2_open_encode<'a>(&'a mut self, v: View<'_>, assets: &Assets) -> &'a Sample {
        assert!(v.combat.is_some());
        self.prepare_with_context(v,assets,false).finish();
        &self.sample
    }
    pub(super) fn find(&self, z: Z, i: usize) -> i32 {""")
    text=swap(text,"    fn state(&mut self, v: View<'_>) {","    fn state(&mut self, v: View<'_>, run_context: bool) {")
    start=text.index("        for (i, (xy, kind, edges)) in v.map.iter().enumerate() {")
    end=text.index("        if let Some(b) = v.combat {", start)
    return text[:start]+"        if run_context {\n"+text[start:end]+"        }\n"+text[end:]


def frame(text):
    text=swap(text,"            self.map = Arc::new(","            crate::perf21_clock::count(\"tp2_map_rebuilds\",1);\n            self.map = Arc::new(")
    return swap(text, "    pub fn environment(&self) -> &Environment {", """    pub fn tp2_shared_search_map(&self, salt: u64) -> Self {
        Self { env:self.env.search_copy(salt), nav:Navigation::default(), map:self.map.clone() }
    }
    pub fn environment(&self) -> &Environment {""")


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("id")
    cli.add_argument("--reuse-target", help="Reuse dependency intermediates of this study, with a distinct executable name")
    cli.add_argument("--allocation-meter", action="store_true", help="Build a separate allocation diagnostic")
    args = cli.parse_args()
    started=datetime.now().astimezone().isoformat()
    assert args.id.isascii() and args.id.replace("-", "").isalnum()
    assert shutil.disk_usage(ASSET).free >= 153_000_000_000
    observer = TP1 / "o96-build-v3/artifact.json"
    original = read(observer)
    open_pin(original["binary"])
    for ref in original["source"]:
        open_pin(ref)
    out = ROOT / args.id
    out.mkdir(parents=True, exist_ok=False)
    source = out / "source"
    shutil.copytree(observer.parent / "source", source)
    # Fingerprint the complete source before and after applying narrow materialized overlays.
    save(out / "parent-tree.json", [pin(p) for p in sorted((observer.parent / "source").rglob("*")) if p.is_file()])
    name = "rep_tp2_o96_lab" if args.reuse_target is None else "rep_tp2_o96_" + args.id.replace("-", "_")
    cargo = source / "Cargo.toml"
    cargo.write_bytes(swap(cargo.read_text(encoding="utf-8"), 'name="rep_tp1_o96_profile"', f'name="{name}"').encode())
    model = source / "src/capacity/model.rs"
    model.write_bytes(actor(model.read_text(encoding="utf-8")).encode())
    shutil.copyfile(HERE / "native/actor_compute.rs", model.with_name("tp2_compute.rs"))
    collector = source / "src/bin/collect.rs"
    collector.write_bytes(collect(collector.read_text(encoding="utf-8")).encode())
    for file_name, transform in (("encode.rs",encoder),("frame.rs",frame)):
        path=source / "src/entity_input" / file_name
        path.write_bytes(transform(path.read_text(encoding="utf-8")).encode())
    forecast = collector.with_name("battle_local.rs")
    with forecast.open("ab") as stream:
        stream.write(b'\ninclude!("tp2_forecast.rs");\n')
    shutil.copyfile(HERE / "native/forecast.rs", forecast.with_name("tp2_forecast.rs"))
    memo = (REPO / "experiments/m1-rep-21-perf-1/actor_memo.rs").read_text(encoding="utf-8")
    memo = swap(memo, '        bucket.push(Entry', '''        super::perf21::count("tp2_memo_inserts",1);
        let payload = packed.bytes() + graph.kinds.len()*2 + graph.send.len()*12 + graph.recv.len()*8 + computed.len()*4;
        super::perf21::count("tp2_memo_payload_bytes",payload as u64);
        bucket.push(Entry''')
    collector.with_name("tp2_actor_memo.rs").write_bytes(memo.encode())
    if args.allocation_meter:
        entry=collector.with_name("rep4a1.rs")
        code=swap(entry.read_text(encoding="utf-8"), "static ALLOCATOR: System = System;",
                  "static ALLOCATOR: Meter = Meter;")
        code=swap(code,"    unsafe fn dealloc(&self, p: *mut u8, l: Layout) {",'''    unsafe fn realloc(&self, p: *mut u8, l: Layout, new_size: usize) -> *mut u8 {
        let new = System.realloc(p,l,new_size);
        if !new.is_null() {
            CALLS.fetch_add(1,Relaxed);
            BYTES.fetch_add(new_size,Relaxed);
            if new_size>=l.size() {
                let increase=new_size-l.size();
                PEAK.fetch_max(LIVE.fetch_add(increase,Relaxed)+increase,Relaxed);
            } else {
                LIVE.fetch_sub(l.size()-new_size,Relaxed);
            }
        }
        new
    }
    unsafe fn dealloc(&self, p: *mut u8, l: Layout) {''')
        entry.write_bytes(code.encode())
    rust = next((REPO.parent / "infra3a-tools/build-rustup/toolchains").glob("*/bin/rustc.exe"))
    version = subprocess.run([rust,"-Vv"], check=True, capture_output=True, text=True).stdout
    target = out / "target"
    if args.reuse_target:
        assert args.reuse_target.isascii() and args.reuse_target.replace("-", "").isalnum()
        target = (ROOT / args.reuse_target / "target").resolve(strict=True)
        assert target.parent.parent == ROOT.resolve(strict=True)
    exe = compile_native(cargo, name, 4, target)
    save(out / "artifact.json", dict(binary=pin(exe), parent=pin(observer), rust=version, allocation_meter=args.allocation_meter,
         started=started, finished=datetime.now().astimezone().isoformat(),
         source=[pin(path) for path in sorted(source.rglob("*")) if path.is_file()]))


if __name__ == "__main__":
    main()
