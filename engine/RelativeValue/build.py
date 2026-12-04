"""Add an offline continuation entry to a new copy of the frozen REP-12F engine."""

import os
import shutil
import subprocess

from rg_contract import BUILD, EXE, HERE, REPO, SOURCE, bindings, freeze, seal, sha


def insert(text, anchor, new):
    assert text.count(anchor) == 1, anchor
    return text.replace(anchor,new)


def main():
    protocol = freeze()
    engine = BUILD / 'engine'
    shutil.copytree(SOURCE,engine,dirs_exist_ok=True)
    cargo = engine / 'Cargo.toml'
    cargo.write_text(insert(cargo.read_text('utf8'),'name="rep12f"','name="rep12g"'),encoding='utf8')
    collector = engine / 'src/bin/collect.rs'
    assert sha(collector)==protocol['frozen_native']['collector']['sha256']
    text = collector.read_text('utf8')
    text = insert(text,'        if let Some(variant)=job["practice_build"].as_u64(){', '''        let sampled_root = job["paired_sample"].as_u64();
        let audit_tape = job["paired_audit"].as_array();
        if sampled_root.is_some() || audit_tape.is_some() {
            assert!(practice && job["eval"]==true && job["search"]!=true && !assisted);
            if let Some(key)=sampled_root {
                let old_board=frame.view().combat.cloned();
                let old_menu=frame.view().menu.to_vec();
                let mut private= d.environment().clone();
                if let Some(other)=job["paired_scramble_first"].as_u64() {
                    private=private.paired_world(other);
                }
                d=Driver::from_environment(private.paired_world(key));frame=d.observe();
                let new_view=frame.view();
                assert_eq!(old_board.as_ref(),new_view.combat,"public root changed under paired sampling");
                assert_eq!(&old_menu[..],new_view.menu,"public legal bindings changed");
            }
        }
        if let Some(tape)=audit_tape {
            report.push(paired::verify(&mut d,frame,tape));
            continue;
        }
        if let Some(variant)=job["practice_build"].as_u64(){''')
    text = insert(text, '        let idx=p.actions.iter().position(|a|a[2] as usize==native).unwrap_or_else',
                  '''        if sampled_root.is_some() && (native>=v.menu.len() || v.masked==Some(native)) {
            break "ConditionalIllegalAction".into();
        }
        let idx=p.actions.iter().position(|a|a[2] as usize==native).unwrap_or_else''')
    text += '\n#[path="paired.rs"] mod paired;\n'
    collector.write_text(text,encoding='utf8')
    shutil.copyfile(HERE / 'paired.rs', collector.with_name('paired.rs'))
    environment = engine / 'src/environment.rs'
    environment.write_text(insert(environment.read_text('utf8'),'    pub fn search_copy(&self,seed:u64)->Self{',
        '''    // Offline conditional labels only. Keep the real, materialized native card semantics.
    pub fn paired_world(&self, seed: u64) -> Self {
        let mut copy = self.clone();
        let combat = copy.rm.combat.as_mut().expect("paired combat root");
        assert!(!combat.player.deferred_draw_order && combat.allies.is_empty());
        combat.run_rng = sts2_core::run_rng_set::RunRngSet::new_for(combat.game_version, seed);
        sts2_core::blindfold::blindfold_root(combat, seed);
        copy
    }

    pub fn search_copy(&self,seed:u64)->Self{'''),encoding='utf8')
    tools=REPO.parent/'infra3a-tools'
    bins=next((tools/'build-rustup/toolchains').glob('*/bin'))
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ['PATH'],CARGO_HOME=str(tools/'build-cargo'),
             CARGO_TARGET_DIR=str(BUILD/'target'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob('*gcc.exe'))))
    subprocess.run([bins/'cargo.exe','--config',tools/'local.toml','build','--offline','--release','-j','12','--features',
                    'rep3-probe','--bin','rep12g','--manifest-path',cargo],env=env,check=True)
    seal('build.json',dict(executable=bindings(EXE),collector=bindings(collector),environment=bindings(environment),
                           audit_source=sha(HERE/'paired.rs'),attachment=sha(HERE/'build.py')))


if __name__=='__main__':
    main()
