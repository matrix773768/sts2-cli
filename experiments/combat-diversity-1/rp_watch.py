"""Passive source probes. Build in an isolated copy for event replay only."""
from rp_compile import *
def build():
    safe()
    parent=read(B/'rep22_act2_1.json')
    source=B/parent['dir']
    work=B/('events'+str(time.time_ns()))
    shutil.copytree(source,work)
    register(work,'witness',D1/'witness.rs')
    with (work/'src/bin/witness.rs').open('a',encoding='utf8') as f:
        f.write('\n'+(CE/'routes.rs').read_text(encoding='utf8').replace('//!','//'))
    base=ASSET/'engine-builds/rep12a1-v1/simulation'
    sim=work/'sim';shutil.copytree(base,sim);cargo=work/'Cargo.toml'
    text=cargo.read_text();assert text.count(base.as_posix())==2
    cargo.write_text(text.replace(base.as_posix(),sim.as_posix()))
    core=sim/'crates/sts2-core/src';edits=set()
    def change(path,old,new,after=''):
        p=core/(path+'.rs') if not path.startswith('@') else sim/'crates/sts2-content/src/cards/ironclad'/(path[1:]+'.rs')
        s=p.read_text('utf8');off=s.index(old,s.index(after))
        p.write_text(s[:off]+new+s[off+len(old):],encoding='utf8')
        edits.add(p.relative_to(sim).as_posix())
    change('lib','', (D1/'tap.rs').read_text()+'\n','pub use powers::PowerKind;')
    change('event_log','    state.combat_log.event_log.recording()','    let _=state; true','pub fn armed(')
    mark='pub fn record(state: &mut crate::CombatState, entry: EventLogEntry) {'
    change('event_log',mark,mark+'''
    match &entry {
        EventLogEntry::CardDrawn{card,upgraded,from_hand_draw}=>crate::cd1_push(format!("draw {card:?} {upgraded} {from_hand_draw}")),
        EventLogEntry::CardGenerated{card,upgraded,pile,..}=>crate::cd1_push(format!("generate {card:?} {upgraded} {pile}")),
        EventLogEntry::CardExhausted{card,..}=>crate::cd1_push(format!("exhaust {card:?}")),
        EventLogEntry::DamageReceived{receiver,unblocked,blocked,..}=>crate::cd1_push(format!("damage {unblocked} {blocked} {receiver:?}")),
        EventLogEntry::BlockGained{amount,receiver}=>crate::cd1_push(format!("gain {amount} {receiver:?}")),
        _=>{}
    }''')
    for marker,idx,auto in [('let (pl_id, pl_up) = (pl.card_id, pl.upgraded);','pl','manual'),('let (id, up) = (inst.card_id, inst.upgraded);','inst','auto')]:
        change('combat_loop',marker,marker+'\n crate::cd1_push(format!("'+auto+' {}",crate::cd1_uid(state,Some('+idx+'.uid))));')
    line='state.player.block = state.player.block.saturating_add(final_block);'
    change('card_effects',line,line+'''
    if final_block>0 {crate::cd1_push(format!("block {} {} {}",final_block,state.player.block,crate::cd1_uid(state,card_source)));}''')
    line='state.player.exhaust.push(uid);'
    change('card_effects',line,line+'''
    crate::cd1_push(format!("push {} {}",uid.get(),crate::cd1_uid(state,resolving_card_uid(state))));''','pub fn exhaust_card_uid(')
    line='state.combat_log.cards_exhausted_this_turn ='
    change('hooks',line,'''crate::cd1_push(format!("enter {} {} {}",ctx.card_uid.map(|x|x.get()).unwrap_or(0),
             ctx.card_uid.map(|x|state.player.exhaust.contains(&x)).unwrap_or(false),caused_by_ethereal));
    '''+line,'pub fn dispatch_after_card_exhausted(')
    for action,label in [('crate::card_effects::gain_block_player_unpowered(state, amount)','feel'),('state.draw_into_hand_card_effect(amount)','dark')]:
        before=('let _ = ' if label=='dark' else '')+action+';'
        change('hooks',before,'let achieved = '+action+'; crate::cd1_push(format!("'+label+' {} {}",ctx.card_uid.map(|x|x.get()).unwrap_or(0),achieved));','pub fn dispatch_after_card_exhausted(')
    line='crate::event_log::flash_player_power(state, PowerKind::Juggernaut);'
    change('hooks',line,line+' crate::cd1_push(format!("jug {} {}",ctx.amount,crate::cd1_uid(state,ctx.card_source)));')
    line='ValueProps::UNPOWERED,\n                    None,\n                );'
    change('hooks',line,line+' crate::cd1_push("jug_done".into());','crate::cd1_push(format!("jug ')
    line='if kind != PowerKind::Blur {'
    change('hooks',line,'''if kind==PowerKind::Barricade && matches!(_ctx.cleared,Some(CreatureRef::Player)){
        crate::cd1_push(format!("keep {}",state.player.block));
    }
    '''+line,'pub fn dispatch_after_preventing_block_clear(')
    line='hooks::dispatch_after_block_cleared(state, &ctx);'
    change('combat_loop',line,'crate::cd1_push(format!("retained {}",state.player.block));'+line,'let power_preventer = hooks::block_clear_preventer')
    for path,label in [('ashen_strike','ash'),('body_slam','slam')]:
        line='let _ = deal_damage_player_to_enemy(state, t, dmg);'
        change('@'+path,line,'''sts2_core::cd1_push(format!("'''+label+''' {} {} {} {}",dmg,state.player.block,
          sts2_core::cd1_uid(state,sts2_core::card_effects::resolving_card_uid(state)),
          state.player.exhaust.iter().map(|u|u.get().to_string()).collect::<Vec<_>>().join(",")));
          '''+line+' sts2_core::cd1_push("attack_done".into());')
    change('combat_loop','let _ = state.player.remove_potion_at(slot);','crate::cd1_push("fairy".into()); let _ = state.player.remove_potion_at(slot);','fn try_fairy_in_a_bottle_prevent_death')
    change('relic_effects/lizard_tail','state.relics[relic_idx].counter = 1;','state.relics[relic_idx].counter = 1; crate::cd1_push("lizard".into());')
    if sys.argv[1:]==['v2']:
        line='sts2_core::combat_loop::fire_after_card_exhausted('
        change('@helpers',line,'''sts2_core::cd1_push(format!("push {} {}",uid.get(),sts2_core::cd1_uid(state,sts2_core::card_effects::resolving_card_uid(state))));
        '''+line,'pub(crate) fn exhaust_hand_card(')
        line='let auto = Self::kind_autoresolves_when_forced(pc.kind)'
        change('lib',line,'''if matches!(pc.kind,ChoiceKind::ExhaustFromHand){
            cd1_push(format!("prompt {}",cd1_uid(self,crate::card_effects::resolving_card_uid(self))));
        }
        '''+line,'pub fn open_hand_choice(')
        line='let tail = match pc.post_effect {'
        change('lib',line,'''for token in &uids{cd1_push(format!("picked {}",token.get()));}
        '''+line,'fn resolve_exhaust_from_hand(')
        line='EventLogEntry::CardExhausted{card,..}=>'
        change('event_log',line,'''EventLogEntry::PowerReceived{power,amount,receiver,..}=>crate::cd1_push(format!("power {power:?} {amount} {} {receiver:?}",crate::cd1_uid(state,crate::card_effects::resolving_card_uid(state)))),
        '''+line,'pub fn record(state:')
    print('patched',edits,flush=True)
    version='2' if sys.argv[1:]==['v2'] else ''
    files=compile_rs(work,['witness'],B/('observed'+version))
    print(put(B/('witness'+version+'.json'),dict(parent=pin(B/'rep22_act2_1.json'),base={p:sha(base/p) for p in edits},
          edits={p:sha(sim/p) for p in edits},dir=work.name,binary=files['witness'],source=sha(work/'src/bin/witness.rs'))))
if __name__=='__main__':build()
