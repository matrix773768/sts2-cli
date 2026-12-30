// Test only. Build from the frozen executable's source, never execute these
// modified public observations in a physical environment or in a rollout.
fn fault_tests(v:View)->usize{
    let b=v.combat.unwrap();
    for (a,&p) in v.menu.iter().enumerate(){
        let PlayCard{hand_idx,target}=p else{continue};
        if Some(a)==v.masked||b.hand[hand_idx].cost<0||b.hand[hand_idx].cost>b.energy{continue}
        let card=b.hand[hand_idx].clone();
        let tgt=target.map(|t|t as usize);
        let use1=json!({"card":&card,"target":tgt,"enemy":tgt.map(|t|&b.enemies[t].kind),
             "max":tgt.map(|t|b.enemies[t].max_hp),"cut":0,"debt":-999,
             "min":b.turn,"until":b.turn});
        let mut board=b.clone();
        let check=|b:&Board,m:&[RunAction],u:&[Value]|bind_use(View{combat:Some(b),menu:m,masked:None,..v},u);
        let mut bad=card.clone();bad.level+=1;
        board.hand=vec![bad,card.clone()];
        let menu=[PlayCard{hand_idx:0,target},PlayCard{hand_idx:1,target}];
        let uses=[use1.clone(),use1.clone()];
        assert_eq!(check(&board,&menu,&uses),Some((1,0)));
        assert!(check(&board,&menu[..1],&uses).is_none());
        board.hand[0]=card.clone();
        board.hand[0].cost+=1;
        assert_eq!(check(&board,&menu,&uses),Some((1,0)));
        board.hand[0]=card.clone();board.hand[0].affliction.push('!');
        assert!(check(&board,&menu[..1],&uses).is_none());
        board.energy=-1;
        assert!(check(&board,&menu,&uses).is_none());
        board.energy=b.energy;
        let mut early=use1.clone();early["min"]=json!(b.turn+1);early["until"]=json!(b.turn+2);
        assert!(check(&board,&menu,&[early.clone()]).is_none());
        board.turn+=1;assert!(check(&board,&menu,&uses).is_none());
        assert_eq!(check(&board,&menu,&[early]),Some((1,0)));
        board.turn=b.turn;
        assert!(bind_use(View{combat:Some(&board),menu:&menu,masked:Some(1),..v},&uses).is_none());
        board.hand.resize(11,card.clone());
        assert!(check(&board,&menu,&uses).is_none());
        board.hand.truncate(2);
        for slot in 0..=1{
            let drink=[DrinkPotion{potion_slot:slot,target}];
            assert!(check(&board,&drink,&uses).is_none());
            assert!(check(&board,&drink,&[json!({"slot":0,"min":b.turn,"until":b.turn,"debt":0,"target":null})]).is_none());
        }
        if let Some(j)=tgt{
            board.enemies[j].hp=0;assert!(check(&board,&menu,&uses).is_none());
            board.enemies[j].hp=1;board.enemies[j].kind.push('!');
            assert!(check(&board,&menu,&uses).is_none());
        }
        return 14+usize::from(tgt.is_some())*2;
    }
    0
}
