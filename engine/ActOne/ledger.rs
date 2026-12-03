use spire_engine::public::CardFact;
#[derive(Default)]
struct Ledger {
    cards:Vec<CardFact>,
    maps:Vec<Vec<((i32,i32),String,Vec<u16>)>>,
}
impl Ledger {
    fn card(&mut self,c:&CardFact)->usize {
        if let Some(i)=self.cards.iter().position(|x|x==c){return i;}
        self.cards.push(c.clone()); self.cards.len()-1
    }
    fn state(&mut self,v:View,boss:Option<&str>)->Value {
        let r=v.run;
        let map=self.maps.iter().position(|m|m==v.map).unwrap_or_else(||{self.maps.push(v.map.clone());self.maps.len()-1});
        json!({"deck":r.deck.iter().map(|c|self.card(c)).collect::<Vec<_>>(),"relics":r.relics,
           "potions":r.potions,"slots":r.potion_slots,"cap":r.belt_capacity,"hp":hp(v),"max":maxhp(v),
           "gold":r.gold,"floor":r.floor,"pos":r.route.last(),"phase":r.phase,"boss":boss,"map":map,
           "moves":v.offers.map_moves.iter().map(|m|m.1).collect::<Vec<_>>()})
    }
    fn end(&self,v:View)->Value {
        json!({"hp":hp(v),"max":maxhp(v),"gold":v.run.gold,"floor":v.run.floor,"cards":v.run.deck.len(),
            "up":v.run.deck.iter().filter(|c|c.level>0).count(),"relics":v.run.relics.len(),"potions":v.run.potions.len()})
    }
}
