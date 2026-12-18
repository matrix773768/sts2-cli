from explore import *
B=Z/'build'
def build():
    safe()
    ref=read(legacy.OS1/'start.json')['engine']['wire']
    source=open_pin(ref).parents[2]
    assert ref['sha256']=='de63ddb824b1e423d5429f1b99eea26d461f45ea68489505efd23cadb585833a'
    tools=REPO.parent/'infra3a-tools'
    bins=next((tools/'build-rustup/toolchains').glob('*/bin'))
    target=B/'target'
    copy=B/('src'+str(time.time_ns()))
    shutil.copytree(source,copy)
    cargo=copy/'Cargo.toml'
    with cargo.open('a') as f:f.write('\n[[bin]]\nname="events"\npath="src/bin/events.rs"\n')
    import re
    base=REPO.parent/'sts2-assets/engine-builds/rep12a1-v1/simulation'
    sim=copy/'simulation'
    shutil.copytree(base,sim)
    core=sim/'crates/sts2-core/src'
    config=cargo.read_text();assert config.count(base.as_posix())==2
    cargo.write_text(config.replace(base.as_posix(),sim.as_posix()))
    def patch(path,old,new,anchor=''):
        p=core/path;data=p.read_text('utf8')
        i=data.index(old,data.index(anchor))
        p.write_text(data[:i]+new+data[i+len(old):],encoding='utf8')
    with (core/'lib.rs').open('a',encoding='utf8') as f:
        f.write('''\nthread_local! { pub static CE: std::cell::RefCell<Vec<String>> = const { std::cell::RefCell::new(Vec::new()) }; }
pub fn ce_tap(x:&str){CE.with(|v|v.borrow_mut().push(x.to_owned()));}
''')
    patch('event_log.rs','    state.combat_log.event_log.recording()','    let _=state; true','pub fn armed(')
    marker='pub fn record(state: &mut crate::CombatState, entry: EventLogEntry) {'
    patch('event_log.rs',marker,marker+'''
    match entry {
        EventLogEntry::CardDrawn{card,upgraded,from_hand_draw}=>crate::ce_tap(&format!("draw:{card:?}:{}:{}",u8::from(upgraded),u8::from(from_hand_draw))),
        EventLogEntry::CardPlayStarted{card,upgraded,auto_played,..}=>crate::ce_tap(&format!("play:{card:?}:{}:{}",u8::from(upgraded),u8::from(auto_played))),
        EventLogEntry::CardGenerated{card,upgraded,pile,..}=>crate::ce_tap(&format!("generated:{card:?}:{}:{pile}",u8::from(upgraded))),
        EventLogEntry::PowerFlashed{power,..}=>crate::ce_tap(&format!("flash:{power:?}")),
        _=>{}
    }''')
    def before(anchor,line,tag,path='hooks.rs',cond='true'):
        patch(path,line,'if '+cond+' { crate::ce_tap("hit:'+tag+'"); }\n            '+line,anchor)
    before('fn retrieve_attacks_from_discard','state.player.hand.push(*uid);','AggressionCard')
    before('fn auto_play_random_attacks_from_hand','// `CardCmd.AutoPlay` -> `OnPlayWrapper`','StampedeCard',cond='played')
    before('let amount = state.player_power_amount(PowerKind::Inferno);','crate::damage::with_deferred_enemy_deaths','InfernoCard',cond='!targets.is_empty()')
    before('let amount = state.player_power_amount(PowerKind::Rupture);','let source_card =','RuptureCard')
    before('PowerKind::DemonForm => {','effects.push(Effect::ApplyPower','DemonFormCard')
    before('PowerKind::CrimsonMantle => {','// C# `CrimsonMantlePower.AfterPlayerTurnStart` grants block','CrimsonMantle')
    before('let has_hellraiser = self.player_power_amount(PowerKind::Hellraiser)','early_auto_played.push(uid);','HellraiserCard','lib.rs')
    src=(CE/'observe.rs').read_text(encoding='utf8')
    src=src.replace('    let mut out=vec![];', '    let mut out=vec![];let mut events=vec![];')
    src=src.replace('        frame=match d.step', '        sts2_core::CE.with(|v|v.borrow_mut().clear());frame=match d.step')
    src=src.replace('    }\n    json!({"rows":out', '''        sts2_core::CE.with(|v|{let mut e=v.borrow_mut();if !e.is_empty(){events.push(json!([i,*e]));e.clear();}});
    }
    json!({"events":events,"rows":out''')
    name='events'
    changed=['event_log.rs','hooks.rs','lib.rs']
    if sys.argv[1:]==['fork']:
        name='echo'
        cargo.write_text(cargo.read_text().replace('name="events"','name="echo"').replace('bin/events.rs','bin/echo.rs'))
        before('fn try_fairy_in_a_bottle_prevent_death','let _ = state.player.remove_potion_at(slot);','FairyInABottle','combat_loop.rs')
        before('LizardTail','state.relics[relic_idx].counter = 1;','LizardTail','relic_effects/lizard_tail.rs')
        changed+=['combat_loop.rs','relic_effects/lizard_tail.rs']
        src=src.replace('        let v=frame.view();','''        if Some(i as u64)==j["at"].as_u64(){
            d=Driver::from_environment(d.environment().paired_world(j["key"].as_u64().unwrap()));
            frame=d.observe();
        }
        let v=frame.view();''')
        src=src.replace('if v.run.act==2 {','if v.run.act==2 && i>=j["at"].as_u64().unwrap() as usize {')
    (copy/f'src/bin/{name}.rs').write_text(src,encoding='utf8')
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(target),
             CARGO_HOME=str(tools/'build-cargo'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob('*gcc.exe'))))
    subprocess.run([bins/'cargo.exe','--config',tools/'local.toml','build','--offline','--locked',
                    '--release','-j','5','--features','rep3-probe','--bin',name,'--manifest-path',cargo],check=True,env=env)
    binary=target/f'release/{name}.exe'
    print(put(B/f'{name}.json',dict(engine=ref,binary=pin(binary),overlay=sha(copy/f'src/bin/{name}.rs'),modified={p:sha(core/p) for p in changed},
          source={str(f.relative_to(source)):sha(f) for f in source.rglob('*') if f.is_file()})))
if __name__=='__main__':build()
