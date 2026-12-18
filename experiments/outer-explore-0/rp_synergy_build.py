from outer import *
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
    with cargo.open('a') as f:f.write('\n[[bin]]\nname="synergy"\npath="src/bin/synergy.rs"\n')
    base=REPO.parent/'sts2-assets/engine-builds/rep12a1-v1/simulation'
    sim=copy/'simulation'
    shutil.copytree(base,sim)
    core=sim/'crates/sts2-core/src'
    config=cargo.read_text();assert config.count(base.as_posix())==2
    cargo.write_text(config.replace(base.as_posix(),sim.as_posix()))
    with (core/'lib.rs').open('a',encoding='utf8') as f:
        f.write('''
thread_local! { pub static OE: std::cell::RefCell<Vec<String>> = const { std::cell::RefCell::new(Vec::new()) }; }
pub fn oe(s:&CombatState,event:&str,n:i32){
    let (hp,t,a,b,g)=(s.player.current_hp,s.turn_number(),s.player_power_amount(PowerKind::Rupture),
        s.player_power_amount(PowerKind::Inferno),s.player_power_amount(PowerKind::Strength));
    OE.with(|v|v.borrow_mut().push(format!("{event}:{n}:{hp}:{t}:{a}:{b}:{g}")));
}
''')
    def edit(path,anchor,old,new):
        p=core/path;data=p.read_text(encoding='utf8');i=data.index(old,data.index(anchor))
        p.write_text(data[:i]+new+data[i+len(old):],encoding='utf8')
    cl='combat_loop.rs'
    call='let ctx = hooks::TurnSideCtx::default();'
    edit(cl,'fn run_after_player_turn_start_cluster(',call,'''if start_idx==0 {crate::oe(state,"start",0);}
    '''+call)
    call='hooks::apply_effects(state, &effects);'
    edit(cl,'hooks::collect_folded_after_player_turn_start_one(state, uid, &ctx)',call,'''
                    if k==crate::PowerKind::Inferno { crate::oe(state,"begin",effects.len() as i32); }
                    hooks::apply_effects(state, &effects);
                    if k==crate::PowerKind::Inferno { crate::oe(state,"end",0); }''')
    h='hooks.rs'
    call='if damage > 0\n        && matches!(ctx.target, CreatureRef::Player)\n        && state.side == Side::Player\n        && power_kind_live(state, PowerKind::Rupture)'
    edit(h,'',call,'''if damage>0 && matches!(ctx.target,CreatureRef::Player) {
        crate::oe(state,if matches!(ctx.dealer,CreatureRef::Player){"self"}else{"other"},damage);
    }
    '''+call)
    anchor='let amount = state.player_power_amount(PowerKind::Rupture);'
    call='state.accumulate_rupture_deferred_strength(card, amount);'
    edit(h,anchor,call,'crate::oe(state,"deferred",amount);'+call)
    call='apply_effect(\n                    state,\n                    Effect::ApplyPower {\n                        target: CreatureRef::Player,\n                        kind: PowerKind::Strength,\n                        amount,\n                        applier: None,\n                    },\n                );'
    edit(h,anchor,call,'crate::oe(state,"rupture",amount);'+call+'crate::oe(state,"gain",amount);')
    call='if power.counter <= 0 {'
    edit(h,'PowerKind::Inferno => {',call,'crate::oe(state,"inferno",power.counter);'+call)
    src=(OLD/'observe.rs').read_text(encoding='utf8')
    src=src.replace('fn observe(j:', '''fn c(s:&sts2_core::CombatState,m:i32,_:bool) {if m == -12 {sts2_core::oe(s,"C",0);}}
fn observe(j:''').replace('    let mut out=vec![];', '    let mut out=vec![];let mut events=vec![];')
    src=src.replace('        frame=match d.step','''        sts2_core::OE.with(|v|v.borrow_mut().clear());
        sts2_core::combat_loop::REP9B_PRE_DRAW.with(|f|f.set(Some(c)));
        frame=match d.step''')
    src=src.replace('    }\n    json!({"rows":out','''        sts2_core::combat_loop::REP9B_PRE_DRAW.with(|f|f.set(None));
        sts2_core::OE.with(|v|{let mut e=v.borrow_mut();if !e.is_empty(){events.push(json!([i,*e]));e.clear();}});
    }
    json!({"events":events,"rows":out''')
    (copy/'src/bin/synergy.rs').write_text(src,encoding='utf8')
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(target),
             CARGO_HOME=str(tools/'build-cargo'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob('*gcc.exe'))))
    subprocess.run([bins/'cargo.exe','--config',tools/'local.toml','build','--offline','--locked',
                    '--release','-j','5','--features','rep3-probe','--bin','synergy','--manifest-path',cargo],check=True,env=env)
    binary=target/'release/synergy.exe'
    print(put(B/'synergy.json',dict(engine=ref,binary=pin(binary),overlay=sha(copy/'src/bin/synergy.rs'),modified={p:sha(core/p) for p in ['hooks.rs','combat_loop.rs','lib.rs']},
          source={str(f.relative_to(source)):sha(f) for f in source.rglob('*') if f.is_file()})))
if __name__=='__main__':build()
