"""Attach mechanism-only sidecars to the frozen open-search derivative."""

import os
import shutil
import subprocess

from fv_contract import BUILD, EXE, HERE, OUT, REPO, SOURCE, bindings, freeze, sha, write


def replace_once(text, old, new):
    assert text.count(old)==1,(old,text.count(old))
    return text.replace(old,new)


def build():
    contract=freeze()
    engine=BUILD/'engine'
    shutil.copytree(SOURCE,engine,dirs_exist_ok=True)
    cargo=engine/'Cargo.toml'
    cargo.write_text(replace_once(cargo.read_text(encoding='utf-8'),'name="rep12c"','name="rep12f"'),encoding='utf-8')
    collector=engine/'src/bin/collect.rs'
    original=collector.read_text(encoding='utf-8')
    assert sha(SOURCE/'src/bin/collect.rs')==contract['source_collector']
    start=original.index('\nuse sts2_core::{Action as ProbeAction, CardUid, CombatState, StepResult};')
    text=original[:start]
    text=replace_once(text,'let mut report = vec![];', '''if jobs[0]["future_replay"]==true {future::replay(work,jobs);return;}
    let mut report = vec![];''')
    text=replace_once(text,'reset_projections();PROBE_ON.with(|x|x.set(job["probe"]==true));let out=open_plan',
        'FUTURE_ON.with(|x|x.set(job["future_features"]==true));let out=open_plan')
    text=replace_once(text,'PROBE_ON.with(|x|x.set(false));','FUTURE_ON.with(|x|x.set(false));')
    text=replace_once(text,'if choices.len()>=2 || (job["probe"]==true && choices.len()==1){','if choices.len()>=2{')
    text=replace_once(text,'"approx_packets":packets','"future_packets":packets')
    text=replace_once(text,'"score_only":!reference || choices.len()<2','"score_only":!reference')
    marker='if PROBE_ON.with(|x|x.get()) {out.approx_packets.push(state.as_ref().map(probe_packet).unwrap_or(Value::Null));}'
    text=replace_once(text,marker,'')
    text=replace_once(text,'out.budget+=queue.len();out','''out.budget+=queue.len();
    if out.choices.len()>=2 && FUTURE_ON.with(|enabled|enabled.get()) {
        out.approx_packets=exact.iter().map(|state|state.as_ref().map(probe_packet).unwrap_or(Value::Null)).collect();
    }
    out''')
    prev='''reset_projections();let mut shell=s.clone();
            shell.run_rng=sts2_core::run_rng_set::RunRngSet::new_for(shell.game_version,0);
            sts2_core::blindfold::belief_root(&mut shell,129);
            HIST_PACKETS.with(|v|v.borrow_mut().push(probe_packet(&shell)));'''
    text=replace_once(text,prev,'HIST_PACKETS.with(|v|v.borrow_mut().push(probe_packet(s)));')
    text=replace_once(text,'job["history_probe"]==true','job["future_history"]==true')
    text=replace_once(text,'"history_probes":HIST_PACKETS','"future_history":HIST_PACKETS')
    text=text.replace('approx_packets','mechanism_packets')
    text+='\n#[path="future.rs"] mod future;\nuse future::{probe_packet,FUTURE_ON,HIST_ENABLED,HIST_PACKETS};\n'
    collector.write_text(text,encoding='utf-8')
    shutil.copyfile(HERE/'future.rs',collector.with_name('future.rs'))
    tools=REPO.parent/'infra3a-tools'
    bins=next((tools/'build-rustup/toolchains').glob('*/bin'))
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ['PATH'],CARGO_HOME=str(tools/'build-cargo'),
             CARGO_TARGET_DIR=str(BUILD/'target'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob('*gcc.exe'))))
    subprocess.run([bins/'cargo.exe','--config',tools/'local.toml','build','--offline','--release','-j','12','--features',
        'rep3-probe','--bin','rep12f','--manifest-path',cargo],env=env,check=True)
    write(OUT/'build.json',dict(executable=bindings(EXE),collector=bindings(collector),probe_source=sha(HERE/'future.rs'),
             attachment=sha(HERE/'build.py'),original=contract['source_collector']))


if __name__=='__main__':
    build()
