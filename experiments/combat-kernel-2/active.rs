// Compiled inside entity_input::frame in a private overlay. No conversion of card identities.
#[derive(Clone)]
pub struct Active {
    combat:sts2_core::CombatState,
    history:Vec<String>,
    revision:u64,
    opening:bool,
}
impl Driver {
    pub fn active(&self)->Active{
        assert_eq!(self.nav.repeat_streak,0);
        let e=&self.env;
        Active{combat:e.rm.combat.as_ref().unwrap().clone(),history:e.history.clone(),revision:e.revision,opening:e.opening}
    }
    pub fn install(&mut self, a:Active){
        let e=&mut self.env;
        e.rm.combat=Some(a.combat);
        e.opening=a.opening;
        e.history=a.history;
        e.revision=a.revision;
    }
    pub fn clean_combat(&self)->bool{
        self.env.rm.phase()==Phase::Combat && self.env.rm.combat.as_ref().is_some_and(|s|!s.is_over)
    }
    pub fn audit_compatible(&self,b:&Self)->bool{
        let x=&self.env;
        let y=&b.env;
        x.perf_equal(y)&&x.history==y.history&&self.nav.repeat_streak==b.nav.repeat_streak&&
        format!("{:?}",x.rm)==format!("{:?}",y.rm)
    }
}
