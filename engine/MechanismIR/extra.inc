// Boundary witnesses using the same board helpers as the frozen card fixtures.
pub fn feed_boundaries() {
    for (hp, upgraded, blocked, gain) in [(5,false,false,3),(5,true,false,4),(80,true,false,0),(5,true,true,0)] {
        let (mut s,t)=fresh_state_with_enemy(hp);
        s.init_player_creature();
        let owner=s.player.creature_uid.unwrap();
        if blocked {
            let p=PowerUid::new(1).unwrap();
            s.powers.push(Power{id:p.0,kind:PowerKind::Minion,amount:1,counter:0,applier:None,skip_next_tick:false});
            s.creatures[0].powers.push(p);
        }
        let uid=push_play_card(&mut s,CardId::Feed,if upgraded{12}else{10},0);
        s.cards[uid.0.get() as usize-1].upgraded=upgraded;
        dispatch(&mut s,CardId::Feed,Some(t));
        assert_eq!(s.creatures.iter().find(|c|c.id==owner.0).unwrap().max_hp,80+gain);
    }
}
pub fn empty_burning_pact() {
    for up in [false,true] {
        let (mut s,_)=fresh_state_with_enemy(50);
        for _ in 0..4 {push_draw_card(&mut s,CardId::StrikeIronclad,CardType::Attack,TargetType::Enemy);}
        let uid=push_play_card(&mut s,CardId::BurningPact,0,0);
        s.cards[uid.0.get() as usize-1].upgraded=up;
        dispatch(&mut s,CardId::BurningPact,None);
        assert!(s.pending_choice.is_none() && s.player.exhaust.is_empty());
        assert_eq!(s.player.hand.len(),if up{3}else{2});
    }
}
pub fn factory_and_play() {
    use sts2_content::cards::v0111::card_pod_for;
    for (id,damage,block) in [(CardId::StrikeIronclad,9,0),(CardId::DefendIronclad,0,8),(CardId::Bash,10,0)] {
        let (mut s,t)=fresh_state_with_enemy(80);
        let mut c=card_pod_for(id,false,s.game_version).unwrap();
        assert!(c.upgrade_for(s.game_version));
        let uid=push_play_card(&mut s,id,0,0);
        c.uid=uid;s.cards[0]=c;
        dispatch(&mut s,id,Some(t));
        assert_eq!((80-s.creatures[0].current_hp,s.player.block),(damage,block));
    }
    let mut bane=card_pod_for(CardId::AscendersBane,false,GameVersion::V0_113_0).unwrap();
    assert!(!bane.upgrade_for(GameVersion::V0_113_0));
}
pub fn power_cards_apply() {
    for (id,power,amount) in [(CardId::FeelNoPainCard,PowerKind::FeelNoPain,4),(CardId::DarkEmbraceCard,PowerKind::DarkEmbrace,1),(CardId::CorruptionCard,PowerKind::Corruption,1)]{
        let (mut s,_)=fresh_state_with_enemy(80);
        push_play_card(&mut s,id,0,0);
        s.cards[0].upgraded=true;
        dispatch(&mut s,id,None);
        assert!(s.powers.iter().any(|p|p.kind==power && p.amount==amount));
    }
}
pub fn anger_copy_and_random_hits() {
    let (mut s,t)=fresh_state_with_enemy(100);
    push_play_card(&mut s,CardId::Anger,8,0);
    s.cards[0].upgraded=true;
    dispatch(&mut s,CardId::Anger,Some(t));
    let copy=s.player.discard[0];
    assert!(s.cards[copy.0.get() as usize-1].upgraded);
    assert_eq!(s.creatures[0].current_hp,92);
    for (up,hits) in [(false,3),(true,4)] {
        let (mut s,_)=fresh_state_with_enemy(100);
        push_play_card(&mut s,CardId::SwordBoomerang,3,0);
        s.cards[0].upgraded=up;
        dispatch(&mut s,CardId::SwordBoomerang,None);
        assert_eq!(s.creatures[0].current_hp,100-3*hits);
    }
}
pub fn offering_and_battle_trance() {
    for (id,draw,loss,energy) in [(CardId::Offering,5,6,2),(CardId::BattleTrance,4,0,0)]{
        let (mut s,_)=fresh_state_with_enemy(80);
        for _ in 0..6 {push_draw_card(&mut s,CardId::StrikeIronclad,CardType::Attack,TargetType::Enemy);}
        let uid=push_play_card(&mut s,id,0,0);
        s.cards[uid.0.get() as usize-1].upgraded=true;
        let before=s.player.energy;
        dispatch(&mut s,id,None);
        assert_eq!((s.player.hand.len(),s.player.current_hp,s.player.energy-before),(draw,80-loss,energy));
    }
}

pub fn version_change_and_modifier() {
    use sts2_content::cards::v0111::card_pod_for;
    assert_eq!(card_pod_for(CardId::Salvo,false,GameVersion::V0_111_0).unwrap().base_damage,12);
    assert_eq!(card_pod_for(CardId::Salvo,false,GameVersion::V0_113_0).unwrap().base_damage,10);
    let (mut s,t)=fresh_state_with_enemy(60);
    s.init_player_creature();
    let uid=push_play_card(&mut s,CardId::StrikeIronclad,6,0);
    s.cards[0].tags=CardTags::one(CardTag::Strike);
    let ctx=sts2_core::relic_effects::ModifyDamageCtx{dealer:s.player.creature_uid,target:t,base_damage:6,props:sts2_core::hooks::ValueProps::MOVE,card:Some(CardId::StrikeIronclad),card_uid:Some(uid)};
    sts2_core::relic_effects::ensure_installed();
    assert_eq!(sts2_core::relic_effects::dispatch_modify_damage_additive(&s,&ctx),0);
    s.relics.push(Relic{id:NonZeroU32::new(1).unwrap(),kind:RelicKind::StrikeDummy,counter:0,is_wax:false,is_melted:false});
    assert_eq!(sts2_core::relic_effects::dispatch_modify_damage_additive(&s,&ctx),3);
}
