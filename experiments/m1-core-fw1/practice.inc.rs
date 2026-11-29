pub fn fw1_practice(seed:u32,prefix:&[usize],recipe:u64)->environment::Environment {
    use sts2_core::{cards::CardId,GameVersion};
    use sts2_content::cards::{spec_index,v0111};
    use CardId::*;
    let mut e=environment::Environment::new(seed);
    let (&last, earlier)=prefix.split_last().expect("natural entry prefix");
    for &i in earlier {
        let o=e.observe();
        e.step(&o,i).expect("natural entry path");
    }
    let before=e.observe();
    assert!(before.combat.is_none());
    let enter=&before.menu[last];
    // Draft up to three actual single-player Ironclad cards at a practice-only root.
    let packages=[
        [Inflame,TwinStrike,Whirlwind],
        [FeelNoPain,TrueGrit,DarkEmbrace],
        [BodySlam,ShrugItOff,Impervious],
        [BattleTrance,Bloodletting,PommelStrike]
    ];
    let deck=&mut e.rm.run_state.master_deck;
    for (j,&card) in packages[(recipe%4) as usize].iter().enumerate(){
        assert!(!spec_index::is_multiplayer_only(card));
        let pod=v0111::card_pod_for(card,j==0 && recipe%8>=4,GameVersion::V0_113_0).expect("supported card");
        assert_eq!(pod.card_id,card);
        // Replace one common starter, then add two picks. All other earned resources persist.
        if j==0 {
            if let Some(pos)=deck.iter().position(|c|matches!(c.card_id,StrikeIronclad|DefendIronclad)){
                deck[pos]=pod;
                continue;
            }
        }
        deck.push(pod);
    }
    let now=e.observe();
    let i=now.menu.iter().position(|a|a==enter).expect("same legal entry");
    e.step(&now,i).expect("enter practice combat");
    assert!(e.observe().combat.is_some());
    e
}

