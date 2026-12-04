"""Generate the night-only executable from immutable REP-12A.1 native sources."""
from identity import *
import shutil
sys.path.insert(0,str(HERE.parent/"CombatValue"))
from build_search import compile_engine
from build import replace
BASE=ASSET/"engine-builds/rep12a1-default-v1"
def build(tag):
    if os.getenv("REP12B_QUIET"):os.environ["CARGO_BUILD_JOBS"]="1"
    dest=ASSET/"engine-builds"/("rep12b-"+tag)
    engine=dest/"engine";shutil.copytree(BASE/"engine",engine,dirs_exist_ok=True)
    p=engine/"Cargo.toml";p.write_text(replace(p.read_text(),'name="rep12a1_default"','name="rep12b"'))
    p=engine/"src/environment.rs";p.write_text(p.read_text()+"\nimpl Environment {\n"+(HERE/"visible.rs").read_text()+"\n}\n")
    p=engine/"src/bin/collect.rs";s=p.read_text()
    anchor="    let mut report = vec![];"
    s=replace(s,anchor,"    if jobs[0].get(\"native_tape\").is_some(){teacher_worlds(jobs,work);return;}\n"+anchor)
    s=replace(s,"let mut queued=std::collections::VecDeque::new();","let mut night_rows=vec![];let mut queued=std::collections::VecDeque::new();")
    anchor="                decisions.push(json!([steps,native,format!"
    s=replace(s,anchor,'                if job["night_labels"]==true{night_rows.push(json!([steps,v.run.floor,v.combat.unwrap().round,native,night_obs(&d,v)]));}\n'+anchor)
    s=replace(s,'"rows":detailed,"search_log":menu_log','"rows":detailed,"night_obs":night_rows,"search_log":menu_log')
    s+='\n'+(HERE/"observe.rs").read_text()
    if tag=="audit-v1":
        s=replace(s,"{teacher_worlds(jobs,work);return;}","{audit_worlds(jobs,work);return;}")
        s+="\n"+(HERE/"tape_audit.rs").read_text()
    if tag not in ("teacher-v1","audit-v1"):
        s=replace(s,'if job["search"]==true && combat && queued.is_empty(){',(HERE/"combo_dispatch.rs").read_text()+' else if job["search"]==true && combat && queued.is_empty(){')
        s+='\n'+(HERE/"combo.rs").read_text()
    if tag not in ("teacher-v1","combo-v1","audit-v1"):
        anchor='        if job["hidden_test"]==true {'
        s=replace(s,anchor,'''        if let Some(mode)=job["private_challenge"].as_str(){
            let swappable=frame.view().combat.unwrap().bag.len()>=2;
            let mut env=d.environment().clone();
            spire_engine::rep3_witness::hidden(&mut env,mode=="order" && swappable,mode=="rng");
            d=Driver::from_environment(env);frame=d.observe();
        }
'''+anchor)
        s=replace(s,'"entry_step":entry_step,"deck":deck,"before":inventory','"entry_step":entry_step,"deck":deck,"after_deck":v.run.deck.iter().map(|c|ledger.card(c)).collect::<Vec<_>>(),"before":inventory')
    if tag=="cached-v1":
        s=replace(s,"steps:usize, chance:usize","cache_hits:usize,logical:usize,steps:usize, chance:usize")
        s=replace(s,"let result=night_plan(","let result=night_plan_cached(")
        s=replace(s,'"order_unlock":st.locks_released','"cache_hits":st.cache_hits,"logical":st.logical,"order_unlock":st.locks_released')
        s+="\n"+(HERE/"cached.rs").read_text()
    if tag in ("branch-v1","cached-v1"):
        for flag in ("combo","search"):
            marker=f'if job["{flag}"]==true && combat && queued.is_empty()'
            s=replace(s,marker,marker+' && steps>=job["night_forced_steps"].as_u64().unwrap_or(0) as usize')
    p.write_text(s);compile_engine(dest,"rep12b")
if __name__=="__main__":build(sys.argv[1])
