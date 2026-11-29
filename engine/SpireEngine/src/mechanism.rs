use crate::{belief::PublicRoot, public::CardFact};
use sts2_core::Action;

/// A public occurrence in the current hand. Callers choosing a duplicate supply the
/// occurrence explicitly; changing the number of matching cards invalidates rebinding.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Play {
    pub card: CardFact,
    pub target: Option<u8>,
    pub occurrence: usize,
    pub multiplicity: usize,
}
impl PublicRoot {
    pub fn describe_play(&self, i: usize) -> Option<Play> {
        let Action::PlayCard { hand_index, target } = *self.legal().get(i)? else {
            return None;
        };
        let b = self.observe();
        let c = b.hand.get(usize::from(hand_index))?;
        Some(Play {
            card: c.clone(),
            target,
            occurrence: b.hand[..usize::from(hand_index)]
                .iter()
                .filter(|x| *x == c)
                .count(),
            multiplicity: b.hand.iter().filter(|x| *x == c).count(),
        })
    }
    pub fn bind_play(&self, play: &Play) -> Option<usize> {
        let b = self.observe();
        let positions: Vec<_> = b
            .hand
            .iter()
            .enumerate()
            .filter(|(_, v)| *v == &play.card)
            .map(|(i, _)| i)
            .collect();
        if positions.len() != play.multiplicity {
            return None;
        }
        let position = *positions.get(play.occurrence)?;
        self.legal().iter().position(|a|matches!(a,Action::PlayCard{hand_index,target} if usize::from(*hand_index)==position && *target==play.target))
    }
    /// Compare both deterministic orders. Failure to bind or any stochastic edge retains
    /// both branches. Equal boards alone never authorize a search transposition.
    pub fn play_orders(&self, a: &Play, b: &Play) -> Option<[PublicRoot; 2]> {
        let follow = |first: &Play, second: &Play| {
            let mut n = self.clone();
            for action in [first, second] {
                let edge = n.expand(n.bind_play(action)?);
                if edge.unresolved != 0. || edge.children.len() != 1 {
                    return None;
                }
                n = edge.children.into_iter().next()?.1;
            }
            Some(n)
        };
        Some([follow(a, b)?, follow(b, a)?])
    }
}
/// Static effect hints for candidate ordering. Dynamic powers, relics and death listeners
/// must still be checked by a rule transition before an ordering can be discarded.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CardEffect {
    Attack,
    Block,
    VulnerableAttack,
    DrawAttack(u8),
    DiscardToTop,
    RandomTarget,
    GenerateAttack,
    Unclassified,
}
impl Play {
    pub fn effect(&self) -> CardEffect {
        match self.card.kind.as_str() {
            "StrikeIronclad" => CardEffect::Attack,
            "DefendIronclad" => CardEffect::Block,
            "Bash" => CardEffect::VulnerableAttack,
            "PommelStrike" => CardEffect::DrawAttack(1 + u8::from(self.card.level > 0)),
            "Headbutt" => CardEffect::DiscardToTop,
            "SwordBoomerang" => CardEffect::RandomTarget,
            "InfernalBlade" => CardEffect::GenerateAttack,
            _ => CardEffect::Unclassified,
        }
    }
}
