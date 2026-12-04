"""Build isolated runtime extensions on top of the byte-pinned REP-12G collector."""

import os
import shutil
import subprocess

from contract import BUILD, EXE, HERE, REPO, SOURCE, bindings, freeze, freeze_file, sha


def replace(source,anchor,addition):
    assert source.count(anchor)==1,anchor
    return source.replace(anchor,addition)


def main():
    p=freeze()
    engine=BUILD/'engine'
    shutil.copytree(SOURCE,engine,dirs_exist_ok=True)
    cargo=engine/'Cargo.toml'
    cargo.write_text(replace(cargo.read_text('utf8'),'name="rep12g"','name="rep12h_night"'),encoding='utf8')
    collector=engine/'src/bin/collect.rs'
    assert sha(collector)==p['paired_engine']['collector']['sha256']
    text=collector.read_text('utf8')
    text=replace(text,'assert!(practice && job["eval"]==true && job["search"]!=true && !assisted);',
        '''assert!(practice && job["eval"]==true && !assisted);
            assert!(job["search"]!=true || (job["offline_pair"]==true && job["force"].is_array()
                && job["reveal"]!=true && job["survey"]!=true));''')
    text=replace(text,'if job["search"]==true && combat && queued.is_empty(){',
        '''if job["search"]==true && combat && queued.is_empty()
            && (job["offline_pair"]!=true || job["force"].get(steps).is_none()) {''')
    text=replace(text,'            if choices.len()>=2{\n                println!', '''            let survey = (job["reveal"]==true || job["survey"]==true) && reference;
            let (random, survey_stats) = if survey {
                night_reveal::classify(&d, salt, 48)
            } else {(vec![], Value::Null)};
            if survey {log["reveal_scan"]=survey_stats;}
            let random_enabled = reference && !random.is_empty();
            if choices.len()>=2 || random_enabled {
                println!''')
    text=replace(text,'"future_packets":packets,"deck":v.run.deck,"score_only":!reference',
        '''"future_packets":packets,"deck":v.run.deck,"score_only":!reference,
                    "random":if random_enabled {Some(&random)}else{None},
                    "root":if random_enabled {Some(b)}else{None}''')
    text=replace(text,'                let chosen:usize=line.trim().parse().unwrap();\n                if reference && choices.len()>=2 {queued=',
        '''                let reply:Value=serde_json::from_str(line.trim()).unwrap();
                let chosen=reply.as_u64().or_else(||reply["deterministic"].as_u64()).unwrap() as usize;
                assert!(chosen<choices.len());
                if let Some(action)=reply["reveal"].as_u64() {
                    assert!(job["reveal"]==true && random_enabled && random.iter().any(|r|r["action"]==action));
                    native=action as usize;
                    log["revealed"]=json!(native);
                    log["deterministic"]=json!(chosen);
                }else if reference && choices.len()>=2 {queued=''')
    text=replace(text,'            if job["one_step"]==true {break "SingleDecision".into();}',
        '''            if job["next_c"]==true && steps>job["force"].as_array().unwrap().len()
                && c_rows.last().is_some_and(|row|row[0]==steps-1) {break "NextConditionalC".into();}
            if job["one_step"]==true {break "SingleDecision".into();}''')
    text=replace(text,'"search_log":menu_log,"settled":settled,"tape":tape', '"search_log":menu_log,"settled":settled,"unsettled_cs":c_rows,"suffix_trace":if job["next_c"]==true {decisions}else{vec![]},"tape":tape')
    text+='\n#[path="night_reveal.rs"] mod night_reveal;\n'
    collector.write_text(text,encoding='utf8')
    shutil.copyfile(HERE/'night_reveal.rs',collector.with_name('night_reveal.rs'))
    envfile=engine/'src/environment.rs'
    assert sha(envfile)==p['paired_engine']['environment']['sha256']
    src=envfile.read_text('utf8')
    src=replace(src,'    pub fn paired_world(&self, seed: u64) -> Self {',
        '''    pub fn night_partial_public(&self) -> Option<Board> {
        self.rm.combat.as_ref().map(public::board)
    }

    pub fn paired_world(&self, seed: u64) -> Self {''')
    envfile.write_text(src,encoding='utf8')
    files=REPO.parent/'infra3a-tools'
    binroot=next((files/'build-rustup/toolchains').glob('*/bin'))
    env=dict(os.environ,PATH=str(binroot)+os.pathsep+os.environ['PATH'],CARGO_HOME=str(files/'build-cargo'),
             CARGO_TARGET_DIR=str(BUILD/'target'),
             CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(binroot.parent.rglob('*gcc.exe'))))
    subprocess.run([binroot/'cargo.exe','--config',files/'local.toml','build','--offline','--release','-j','14',
                    '--features','rep3-probe','--bin','rep12h_night','--manifest-path',cargo],env=env,check=True)
    freeze_file('build.json',dict(executable=bindings(EXE),collector=bindings(collector),environment=bindings(envfile),
                                  reveal_source=sha(HERE/'night_reveal.rs'),builder=sha(HERE/'build.py')))


if __name__=='__main__':
    main()
