// Appended to the frozen REP-7A move/menu, guard and apply implementation.
use crate::environment::Environment;

pub struct Position {
    state: CombatState,
    belt: bool,
    pub board: Board,
}
pub enum EdgeResult { Unknown, Chance, Unsettled, Next(Position) }

impl Position {
    pub fn root(env: &Environment, perturb: bool) -> Self {
        let mut state = env.rm.combat.as_ref().unwrap().clone();
        if perturb { sts2_core::blindfold::blindfold_root(&mut state, 958103); }
        state.run_rng = sts2_core::run_rng_set::RunRngSet::new_for(state.game_version, 0);
        sts2_core::blindfold::belief_root(&mut state, 122901);
        Self { board: board(&state), state, belt: env.rm.run_state.ooc_potion_actions }
    }
    pub fn child(&self, action: RunAction) -> EdgeResult {
        let Some(m) = menu(&self.state,self.belt).into_iter().find(|m| m.binding()==action)
            else { return EdgeResult::Unknown };
        if !guard(&self.board,&m) { return EdgeResult::Unknown }
        let mut state=self.state.clone();
        // Tactical labels intentionally stop before the next turn's draw. C
        // requires the full native decision boundary (or a true terminal).
        let ok=if m.end(){!matches!(sts2_core::apply(&mut state,Action::EndTurn),
            StepResult::IllegalPlay|StepResult::InvalidTarget)}else{apply(&mut state,&m)};
        if self.state.run_rng.combat_counter_fingerprint()!=state.run_rng.combat_counter_fingerprint()
            || self.state.rng.counter()!=state.rng.counter() { return EdgeResult::Chance }
        if !ok { return EdgeResult::Unsettled }
        EdgeResult::Next(Self {board:board(&state),state,belt:self.belt})
    }
    // Integrate a fixed physical action. Never choose a continuation per sample.
    pub fn distribution(&self, action:RunAction, opening:bool, steps:&mut usize)
        -> Option<(&'static str,Vec<(f64,Position)>)> {
        let m=menu(&self.state,self.belt).into_iter().find(|m|m.binding()==action)?;
        if !guard(&self.board,&m) || m.end() {return None}
        let kind=match action {
            RunAction::PlayCard{hand_idx,..}=>self.board.hand[hand_idx].kind.as_str(),
            _=>return None,
        };
        if matches!(kind,"InfernalBlade"|"SwordBoomerang") {
            let mut out=vec![];
            let start=*steps;
            if !self.events(&m,&mut vec![],1.,steps,start+96,&mut out) {return None}
            let mass:f64=out.iter().map(|(p,_)|p).sum();
            return ((mass-1.).abs()<1e-9).then_some(("exact",out))
        }
        // The public opening certificate identifies the conditional shuffle law.
        // With an empty unknown middle, the only hidden order is a new reshuffle.
        if !(self.board.bag.is_empty() || opening) ||
            !matches!(kind,"ShrugItOff"|"PommelStrike"|"Offering") {return None}
        let mut out=vec![];
        for seed in [41081,58997,68111,20743,69709,61099,17923,75527] {
            let mut state=crate::belief::rolling_sample(&self.state,seed);
            *steps+=1;
            if !apply(&mut state,&m) {return None}
            out.push((0.125,Self{board:board(&state),state,belt:self.belt}));
        }
        Some(("sample",out))
    }
    fn events(&self,m:&Move,trace:&mut Vec<usize>,mass:f64,steps:&mut usize,limit:usize,
              out:&mut Vec<(f64,Position)>)->bool {
        if *steps>=limit {return false}
        *steps+=1;
        let mut state=self.state.clone();
        let (ok,next)=sts2_core::engine_chance::replay(trace,||apply(&mut state,m));
        if let Some((_,width))=next {
            for i in 0..width {
                trace.push(i);
                let complete=self.events(m,trace,mass/width as f64,steps,limit,out);
                trace.pop();
                if !complete{return false}
            }
            return width>0
        }
        if !ok || self.state.run_rng.combat_counter_fingerprint()!=state.run_rng.combat_counter_fingerprint()
            || self.state.rng.counter()!=state.rng.counter(){return false}
        out.push((mass,Self{board:board(&state),state,belt:self.belt}));
        true
    }
    // Only the sanitized combat is projected. The shell supplies the same public run
    // context as the real encoder and is never stepped into rewards or the next room.
    pub fn frame(&self, context:&Environment) -> crate::entity_input::Frame {
        let mut shell=context.clone();
        shell.rm.combat=Some(self.state.clone());
        Driver::from_environment(shell).observe()
    }
}

#[cfg(test)]
mod rolling_tests {
    use super::*;
    use sts2_core::cards::CardId::{self,*};
    fn position(hand:&[(CardId,bool)],bag:&[(CardId,bool)],discard:&[(CardId,bool)])->Position{
        let mut state=crate::belief::rolling_fixture(hand,bag,discard);
        sts2_core::blindfold::belief_root(&mut state,122901);
        Position{board:board(&state),state,belt:false}
    }
    #[test]
    fn exact_target_and_generated_card_support() {
        for id in [SwordBoomerang,InfernalBlade] {
            let p=position(&[(id,false)],&[],&[]);
            let a=menu(&p.state,false).iter().find(|m|matches!(m.binding(),RunAction::PlayCard{..})).unwrap().binding();
            let mut work=0;
            let (mode,children)=p.distribution(a,false,&mut work).unwrap();
            assert_eq!(mode,"exact");
            assert!((children.iter().map(|(w,_)|w).sum::<f64>()-1.).abs()<1e-9);
            assert!(work>children.len());
            if id==SwordBoomerang{
                let mut masses=std::collections::BTreeMap::new();
                for (w,n) in children{*masses.entry(n.board.enemies[0].hp).or_insert(0.)+=w}
                assert_eq!(masses.into_values().collect::<Vec<_>>(),vec![0.125,0.375,0.375,0.125]);
            }else{
                assert!(children.len()>8);
                let count=children.len();
                let kinds:HashSet<_>=children.iter().map(|(_,n)|n.board.hand.last().unwrap().kind.as_str()).collect();
                assert_eq!(kinds.len(),count);
                assert!(children.iter().all(|(w,_)|(w*count as f64-1.).abs()<1e-9));
            }
        }
    }
    #[test]
    fn unknown_draw_middle_needs_a_public_law(){
        let bag=[(Bash,false),(DefendIronclad,false),(StrikeIronclad,false)];
        for (unknown,discard,accepted) in [(&bag[..],&[][..],false),(&[][..],&bag[..],true)]{
            let p=position(&[(PommelStrike,false)],unknown,discard);
            let a=menu(&p.state,false).iter().find(|m|matches!(m.binding(),RunAction::PlayCard{..})).unwrap().binding();
            let result=p.distribution(a,false,&mut 0);
            assert_eq!(result.is_some(),accepted);
            if let Some((mode,out))=result {
                assert_eq!(mode,"sample");assert_eq!(out.len(),8);
                assert!(out.iter().all(|(w,n)|*w==0.125 && n.board.hand.len()==1));
            }
        }
    }
}
