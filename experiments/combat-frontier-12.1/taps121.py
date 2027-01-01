"""Add write-only event taps to a private copy of the pinned guarded crate."""
from lab121 import *
def tap(space):
    extended=space.name!='rules'
    raw=ROOT/'sts2-assets/experiment-logs/combat-por-2/run01/build/guarded/simulation'
    hashes={}
    for file in [raw/'Cargo.toml',*(raw/'crates').rglob('*')]:
        if not file.is_file():continue
        name=file.relative_to(raw).as_posix()
        data=file.read_bytes()
        if name.startswith('crates/sts2-core/src/') and file.name in ('damage.rs','combat_loop.rs','hooks.rs','card_effects.rs','cards.rs'):
            s=data.decode('utf8')
            def after(mark,code):
                nonlocal s
                if mark.startswith('power.amount'):
                    i=s.index(mark,s.index('Effect::TickPowerOrSkip { listener, delta } =>'))+len(mark)
                    s=s[:i]+code+s[i:]
                    return
                assert s.count(mark)==1,(name,mark)
                s=s.replace(mark,mark+'\n'+code+'\n')
            if extended and file.name=='cards.rs':
                # Non-deferred, unpinned fast path bypasses pop_next_card.
                mark='player.hand.extend_from_slice(&player.draw[..k]);'
                assert s.count(mark)==1
                s=s.replace(mark,'if k>0 {crate::rep12_random_barrier();}'+mark)
            if extended and file.name=='hooks.rs':
                after('let spent = if power.counter > 0 { power.counter } else { amount };',
                    'if crate::damage_trace::armed(){crate::damage_trace::record("Vigor".into(),power.id.get(),"spend121".into(),spent,0,0,power.amount,power.amount-spent,0);}')
            if extended and file.name=='card_effects.rs':
                a=s.index('fn fire_after_power_applied_with(')
                j=s.index('if kind == PowerKind::Lullaby',a)
                s=s[:j]+'''if crate::damage_trace::armed() && state.player.creature_uid==Some(target_uid){
                    crate::damage_trace::record(format!("{:?}",kind),target_uid.0.get(),"applied121".into(),delta,0,0,0,0,i32::from(state.round));
                }
                '''+s[j:]
            if file.name=='damage.rs':
                a='Some(c) => format!("enemy:{}", c.monster_id.0),'
                assert s.count(a)==1
                s=s.replace(a,'Some(c) => format!("enemy:{}#{}", c.monster_id.0, uid.0.get()),')
            if file.name=='combat_loop.rs':
                after('let kind = intent.map_or_else(|| "None".to_string(), |i| format!("{:?}", i.kind()));',
                    'crate::damage_trace::record(format!("{}:{}",who,kind),enemy_uid.0.get(),"launch121".into(),0,0,0,0,0,i32::from(state.round));')
            if file.name=='hooks.rs':
                after('let spent = if p.counter > 0 { p.counter } else { p.amount };',
                    'if crate::damage_trace::armed(){crate::damage_trace::record("Vigor".into(),p.id.get(),"spend121".into(),spent,0,0,p.amount,p.amount-spent,0);}')
                after('power.amount = power.amount.saturating_add(delta).max(0);',
                    'if crate::damage_trace::armed(){crate::damage_trace::record(format!("{:?}",power.kind),power.id.get(),"tick121".into(),delta,0,0,power.amount-delta,power.amount,0);}')
                a=s.index('PowerKind::DemonForm => {')
                j=s.index('effects.push(Effect::ApplyPower {',a)
                s=s[:j]+'''if crate::damage_trace::armed(){crate::damage_trace::record("DemonForm".into(),power.id.get(),"growth121".into(),power.amount,0,0,0,0,0);}
            '''+s[j:]
            if file.name=='card_effects.rs':
                a=s.index('fn apply_power_to_creature_with_applier_inner(')
                j=s.index('if amount <= 0',a)
                s=s[:j]+'''if crate::damage_trace::armed() && state.player.creature_uid==Some(target_uid){
                    crate::damage_trace::record(format!("{:?}",kind),target_uid.0.get(),"requested121".into(),amount,0,0,0,0,i32::from(state.round));
                }
                '''+s[j:]
            if space.name=='rulespr4' and file.name=='hooks.rs':
                a=s.index('Effect::TickPowerOrSkip { listener, delta } =>')
                i=s.index('if let Some(power) = state.powers.get_mut_by_id(uid.0)',a)
                s=s[:i]+'''let owned121=crate::damage_trace::armed() && state.player_power_uids().iter().any(|p| p.0==uid.0);
                '''+s[i:]
                assert s.count('"tick121".into()')==1
                s=s.replace('"tick121".into()', '(if owned121 {"tick121"} else {"enemy_tick121"}).into()')
            data=s.encode()
        put(space/name,data)
        hashes[name]=[digest(file),digest(space/name)]
    save(space.with_suffix('.json'),hashes)
    return raw
