"""Build opt-in native executables from pinned upstream sources in a new directory."""
import shutil

from op_paths import BS, OUT as OP, open_pin, pin, read, save
from build21 import compile_native

from bench import HERE


def replace(text, before, after):
    if text.count(before) != 1:
        raise ValueError(f"Frozen source anchor expected once: {before!r}")
    return text.replace(before,after,1)


def proof_collect(text):
    text += '\n#[path="perf21_proof.rs"] mod perf21_proof;\n'
    text = replace(text,'    let mut report = vec![];', '''    let mut report = vec![];
    let profiled = jobs.as_array().unwrap().iter().any(|job| job["perf21_profile"]==true);
    let _ = perf21_proof::take_counts();
    use spire_engine::perf21_clock;''')
    text = replace(text,'        let seed = job["seed"].as_u64().unwrap() as u32;', '''        let seed = job["seed"].as_u64().unwrap() as u32;
        let prof = job["perf21_profile"] == true;
        perf21_clock::set_active(prof);
        perf21_proof::invalidate_if_needed(job, fork.is_none());''')
    text = replace(text,'match spire_engine::outer_build::prepare(d,&job["outer_query"],prefix) {',
                   'match perf21_proof::prepare(d,seed,job,prefix,fork.is_none()) {')
    text = replace(text,'                let old_board=frame.view().combat.cloned();', '''                let _condition = perf21_clock::span("condition_total_ns");
                perf21_clock::count("condition_builds", 1);
                let old_board=frame.view().combat.cloned();''')
    text = replace(text,'            let mut replay=paired::verify(&mut d,frame,tape,job["chance_first_c"]==true);', '''            let mut replay={
                let _execute = perf21_clock::span("paired_verify_ns");
                paired::verify(&mut d,frame,tape,job["chance_first_c"]==true)
            };
            perf21_clock::count("paired_proofs", 1);
            perf21_clock::count("paired_executed_actions", replay["actions"].as_array().map_or(0, |a| a.len()) as u64);
            let _compare = perf21_clock::span("evidence_projection_ns");''')
    return replace(text,'    fs::write(work.join("episodes.json"),serde_json::to_vec(&report).unwrap()).unwrap()', '''    let _output = perf21_clock::span("serialize_write_proofs_ns");
    fs::write(work.join("episodes.json"),serde_json::to_vec(&report).unwrap()).unwrap();
    drop(_output);
    perf21_clock::set_active(false);
    if profiled {
        let counts = json!({"cache":perf21_proof::take_counts(),"native":perf21_clock::take()});
        fs::write(work.join("perf21.json"),serde_json::to_vec(&counts).unwrap()).unwrap();
    }''')


def proof_entry(text):
    text += '''
pub fn perf21_replay_battle(driver: Driver, prefix: &[Value]) -> Result<(Driver, Frame), &'static str> {
    let _span = crate::perf21_clock::span("battle_prefix_ns");
    let restored = replay(driver,prefix)?;
    crate::perf21_clock::count("battle_prefix_steps",prefix.len() as u64);
    Ok(restored)
}
'''
    text = replace(text,'    let (driver,frame)=replay(driver,q["prefix"].as_array().ok_or("source_prefix")?)?;', '''    let source = q["prefix"].as_array().ok_or("source_prefix")?;
    let (driver,frame) = {
        let _span = crate::perf21_clock::span("source_prefix_ns");
        let recovered = replay(driver,source)?;
        crate::perf21_clock::count("source_prefix_steps",source.len() as u64);
        recovered
    };
    let initialize = crate::perf21_clock::span("entrance_initialize_ns");''')
    return replace(text,'''    let (driver,frame)=replay(driver,prefix)?;
    Ok((driver,frame,root))''','''    drop(initialize);
    let (driver,frame)=perf21_replay_battle(driver,prefix)?;
    Ok((driver,frame,root))''')


def search_frame(text):
    return replace(text,'''        if before.key != self.env.physical_key() {
            return Err(Outcome::Illegal);
        }
        let index = before.native_index(actor_index).ok_or(Outcome::Illegal)?;
        let a = before.menu[index];
        self.env.apply_public_action(a, before.combat.as_ref())?;
        let mut after = self.observe();''','''        let binding = crate::perf21_clock::span("binding_ns");
        if before.key != self.env.physical_key() {
            return Err(Outcome::Illegal);
        }
        let index = before.native_index(actor_index).ok_or(Outcome::Illegal)?;
        let a = before.menu[index];
        drop(binding);
        {
            let _physics = crate::perf21_clock::span("physics_ns");
            self.env.apply_public_action(a, before.combat.as_ref())?;
        }
        let mut after = {
            let _frame = crate::perf21_clock::span("frame_ns");
            self.observe()
        };''')


def search_collect(text, duplicates=False):
    text += '\nuse spire_engine::perf21_clock as perf21;\n'
    text = replace(text,'let out=open_plan(&d,a,f,r,net,&ranked,salt,job["transition_limit"].as_u64().unwrap_or(32) as usize);',
        '''perf21::set_active(job["perf21_search"]==true);
                let out=open_plan(&d,a,f,r,net,&ranked,salt,job["transition_limit"].as_u64().unwrap_or(32) as usize);
                perf21::set_active(false);''')
    text = replace(text,'        let episode=report.last_mut().unwrap();', '''        let episode=report.last_mut().unwrap();
        if job["perf21_search"]==true { episode["perf21_search"]=perf21::take(); }''')
    start=text.index('fn open_scores(')
    end=text.index('enum BranchFrame',start)
    scores=text[start:end]
    scores=replace(scores,'    let mut encoder=Encoder::default();', '''    perf21::count("actor_calls", 1);
    let encode=perf21::span("actor_encode_ns");
    let mut encoder=Encoder::default();''')
    scores=replace(scores,'    let g=net.graph(&local,&p,r);let logits=net.1.borrow_mut().open_logits(&p,&g);', '''    let g=net.graph(&local,&p,r);
    drop(encode);
    let logits={let _forward=perf21::span("actor_forward_ns");net.1.borrow_mut().open_logits(&p,&g)};
    let _sort=perf21::span("queue_rank_ns");''')
    text=text[:start]+scores+text[end:]
    start=text.index('fn open_plan(')
    end=text.index('#[path="future.rs"]',start)
    plan=text[start:end]
    for before,after in (
        ('    let mut out=OpenMenu::default();','''    let _whole=perf21::span("open_plan_ns");
    perf21::count("roots",1);
    let mut out=OpenMenu::default();
    let initial_copy=perf21::span("copy_ns");'''),
        ('    let frame=shell.observe();let ranked=all_ranked(frame.view(),prior);','''    drop(initial_copy);
    perf21::count("initial_copies",1);
    let frame={let _frame=perf21::span("frame_ns");shell.observe()};
    let init_queue=perf21::span("queue_rank_ns");
    let ranked=all_ranked(frame.view(),prior);'''),
        ('    let mut exact:Vec<Option<sts2_core::CombatState>>=vec![];','''    drop(init_queue);
    let mut exact:Vec<Option<sts2_core::CombatState>>=vec![];'''),
        ('        let node=queue.pop_front().unwrap();let (mut branch,mut frame)=match Rc::try_unwrap(node.parent) {','''        let node={let _queue=perf21::span("queue_rank_ns");queue.pop_front().unwrap()};
        let (mut branch,mut frame)=match Rc::try_unwrap(node.parent) {'''),
        ('                Ok((driver,f))=>(driver,BranchFrame::Owned(f)),','''                Ok((driver,f))=>{perf21::count("owner_moves",1);(driver,BranchFrame::Owned(f))},'''),
        ('                Err(shared)=>(shared.0.clone(),BranchFrame::Shared(shared)),','''                Err(shared)=>{
                    perf21::count("shared_copies",1);
                    let _copy=perf21::span("copy_ns");
                    (shared.0.clone(),BranchFrame::Shared(shared))
                },'''),
        ('            let before=frame.frame();let Some(local)=','''            let bind=perf21::span("binding_ns");
            let before=frame.frame();let Some(local)='''),
        ('            let binding=audit_binding(before.view(),next);','''            let binding=audit_binding(before.view(),next);
            drop(bind);'''),
        ('                    let siblings=(order.len()-1).min(limit.saturating_sub(queue.len()));','''                    let queue_scope=perf21::span("queue_rank_ns");
                    let siblings=(order.len()-1).min(limit.saturating_sub(queue.len()));'''),
        ('                        let parent=Rc::new((branch.clone(),after));','''                        drop(queue_scope);
                        perf21::count("sibling_copies",1);
                        let driver={let _copy=perf21::span("copy_ns");branch.clone()};
                        let _queue=perf21::span("queue_rank_ns");
                        let parent=Rc::new((driver,after));'''),
        ('            let mut equivalent=false;let mut ambiguous=false;','''            let compare=perf21::span("equivalence_ns");
            let mut equivalent=false;let mut ambiguous=false;'''),
        ('            if equivalent{out.duplicates+=1;continue}','''            drop(compare);
            if equivalent{out.duplicates+=1;continue}'''),
    ):
        plan=replace(plan,before,after)
    text = text[:start]+plan+text[end:]
    if duplicates:
        text=replace(text,'perf21::set_active(job["perf21_search"]==true);',
                     'perf21::set_active(job["perf21_search"]==true); perf21::duplicate_root(job["perf21_duplicates"]==true);')
        text=replace(text,'                perf21::set_active(false);',
                     '                perf21::duplicate_root(false); perf21::set_active(false);')
        text=replace(text,'    let _sort=perf21::span("queue_rank_ns");',
                     '''    perf21::actor_input(&p,&g,p.weights.iter().all(|v|v.is_finite()));
    let _sort=perf21::span("queue_rank_ns");''')
        text=replace(text,'            drop(bind);',
                     '            drop(bind); perf21::physical_root(branch.environment(),next);')
    return text


def actor_collect(text):
    text=search_collect(text)
    text+='\n#[path="perf21_actor_memo.rs"] mod perf21_actor_memo;\nuse perf21_actor_memo::ActorMemo;\n'
    text=replace(text,'job["transition_limit"].as_u64().unwrap_or(32) as usize);\n                perf21::set_active(false);',
                 '''job["transition_limit"].as_u64().unwrap_or(32) as usize,
                    job["perf21_actor_cache"].as_bool().unwrap_or(false),job["perf21_actor_shadow"]==true);
                perf21::set_active(false);''')
    text=replace(text,'salt:u64,limit:usize)->OpenMenu{', 'salt:u64,limit:usize,use_memo:bool,shadow:bool)->OpenMenu{')
    text=replace(text,'    let _whole=perf21::span("open_plan_ns");', '''    let _whole=perf21::span("open_plan_ns");
    let mut memo=use_memo.then(||ActorMemo::new(shadow));''')
    text=replace(text,'let order=open_scores(after.view(),a,f,r,net);','let order=open_scores(after.view(),a,f,r,net,&mut memo);')
    text=replace(text,'fn open_scores(v:View,a:&Assets,f:&Features,r:&Rules,net:&Policy)->Vec<usize>{',
                 'fn open_scores(v:View,a:&Assets,f:&Features,r:&Rules,net:&Policy,memo:&mut Option<ActorMemo>)->Vec<usize>{')
    return replace(text,'''    let logits={let _forward=perf21::span("actor_forward_ns");net.1.borrow_mut().open_logits(&p,&g)};''','''    let evaluate=||{
        perf21::count("actor_forward_calls",1);
        let _forward=perf21::span("actor_forward_ns");
        net.1.borrow_mut().open_logits(&p,&g)
    };
    let logits=match memo {Some(cache)=>cache.logits(&p,&g,evaluate),None=>evaluate()};''')


def build(role, output):
    if role in {"run","actor-run"}:
        upstream = read(OP / "native.json")
        upstream = upstream | {"binary":upstream["collector"],"source":upstream["wire"]}
        binary = "rep20_ov_deploy"
    else:
        kind = "proof" if role == "build" else "collector"
        upstream = read(BS / f"native-{kind}.json")
        binary = f"rep20_bs_{kind}"
    open_pin(upstream["binary"])
    old_source = open_pin(upstream["source"])
    root = output / "source"
    shutil.copytree(old_source.parents[2],root)
    cargo = root / "Cargo.toml"
    name = "rep21_perf1_" + role
    cargo.write_text(replace(cargo.read_text(encoding="utf8"),f'name="{binary}"',f'name="{name}"'),encoding="utf8")
    src = root / "src"
    collect = src / "bin/collect.rs"
    changed = [cargo, collect, src/"lib.rs",src/"perf21_clock.rs"]
    shutil.copyfile(HERE / "native_clock.rs",src / "perf21_clock.rs")
    with (src / "lib.rs").open("a",encoding="utf8") as f:
        f.write("\npub mod perf21_clock;\n")
    if role == "build":
        entry = src / "outer_build.rs"
        entry.write_text(proof_entry(open_pin(upstream["entry"]).read_text(encoding="utf8")),encoding="utf8")
        shutil.copyfile(HERE / "proof_cache.rs",src / "bin/perf21_proof.rs")
        changed += [entry,src/"bin/perf21_proof.rs"]
        patch = proof_collect
    else:
        frame = src / "entity_input/frame.rs"
        frame.write_text(search_frame(frame.read_text(encoding="utf8")),encoding="utf8")
        changed.append(frame)
        if role.startswith("actor-"):
            module=src/"bin/perf21_actor_memo.rs"
            shutil.copyfile(HERE/"actor_memo.rs",module)
            changed.append(module)
            patch=actor_collect
        else:
            patch=lambda text:search_collect(text,duplicates=role=="duplicates")
    collect.write_text(patch(old_source.read_text(encoding="utf8")),encoding="utf8")
    exe = compile_native(cargo,name,4,output/"target")
    save(output/"artifact.json",dict(binary=pin(exe),parent=upstream["binary"],source=[pin(p) for p in changed]))
