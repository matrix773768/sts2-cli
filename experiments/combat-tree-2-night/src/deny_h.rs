#[test]
fn seeded_contract_rejects_minigame_and_w_jackpot(){
    let z=sample();
    assert_eq!(z.check_table(SCHEMA),Err(Fault::Unsupported));
    assert_eq!(z.start(SCHEMA,one(0),0,[5,5,0],20,3).err(),Some(Fault::Unsupported));
    let mut foreign=Game{enemy:122,n:TYPES,..Game::default()};
    foreign.cards[0]=Card{kind:253,up:0,energy:3,hit:25,block:0,target:1};
    assert_eq!(foreign.check_table(SCHEMA),Err(Fault::Unsupported));
}
