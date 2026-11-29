//! Model adapter for supported search nodes. A C leaf has zero legal logits and a value.
use crate::{
    belief::{PublicRoot, Sample},
    environment::Observation,
    public::{Board, RunFacts},
};
use sts2_core::Action;
pub(crate) fn play_row(board: &Board, index: usize, target: Option<usize>) -> [f32; 10] {
    let c = &board.hand[index];
    let incoming: i32 = board
        .enemies
        .iter()
        .filter_map(|e| e.attack)
        .map(|(n, h)| n * i32::from(h))
        .sum();
    let damage = c.damage.max(0);
    let bonus = target.and_then(|i| board.enemies.get(i)).map_or(0., |e| {
        if e.hp + e.block <= damage {
            18.
        } else {
            4. / (1. + e.hp as f32 / 10.)
        }
    });
    [
        1.,
        damage as f32,
        c.block.min((incoming - board.block).max(0)) as f32,
        c.cost.max(0) as f32,
        bonus,
        if damage + c.block == 0 { 3. } else { 0. },
        index as f32 + 1.,
        board.energy as f32,
        0.,
        0.,
    ]
}
pub(crate) fn input(
    board: Board,
    actions: Vec<Action>,
    history: &[String],
    context: Option<&RunFacts>,
) -> Option<Observation> {
    let rows = actions
        .iter()
        .map(|a| {
            if let Action::PlayCard { hand_index, target } = a {
                return play_row(&board, usize::from(*hand_index), target.map(usize::from));
            }
            let mut row = [0.; 10];
            row[0] = match a {
                Action::EndTurn => -5.,
                Action::DrinkPotion { .. } => {
                    if board.hp < 30 {
                        16.
                    } else {
                        -9.
                    }
                }
                _ => 1.,
            };
            row
        })
        .collect();
    Some(Observation {
        bindings: crate::environment::Menu::Combat(actions.clone()),
        history: history.to_vec(),
        run: context?.clone(),
        combat: Some(board),
        menu: actions.iter().map(|a| format!("{a:?}")).collect(),
        rows,
        revision: 0,
    })
}
impl PublicRoot {
    pub fn model_input(&self) -> Option<Observation> {
        input(
            self.observe(),
            self.legal(),
            self.history(),
            self.resources(),
        )
    }
}
impl Sample {
    pub fn model_input(&self) -> Option<Observation> {
        input(
            self.observe(),
            self.legal(),
            self.history(),
            self.resources(),
        )
    }
}
