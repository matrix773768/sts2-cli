/// Optional collector contracts. Stage identifies the encounter at combat entry.
#[derive(Copy, Clone)]
pub enum Boundary {
    Historical,
    Nonfinal,
}
impl Boundary {
    pub fn parse(key: &str) -> Self {
        match key {
            "fw-early/historical-v1" => Self::Historical,
            "fw-early/nonfinal-v1" => Self::Nonfinal,
            _ => panic!("unknown reward contract {key}"),
        }
    }
    pub fn transition(self, advanced: u32, won_stage: u8, victory: bool) -> f32 {
        let last = match self {
            Self::Historical => 2,
            Self::Nonfinal => 3,
        };
        0.002 * advanced as f32
            + if (1..=last).contains(&won_stage) {
                0.05
            } else {
                0.
            }
            + if victory { 1. } else { 0. }
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn two_boss_boundaries() {
        for (rule, third) in [(Boundary::Historical, 0.), (Boundary::Nonfinal, 0.05)] {
            let actual = [
                (2, 0, false),
                (0, 1, false),
                (1, 2, false),
                (0, 3, false),
                (0, 0, false),
                (0, 4, false),
                (0, 0, true),
            ]
            .map(|(floor, stage, end)| rule.transition(floor, stage, end));
            assert_eq!(actual, [0.004, 0.05, 0.052, third, 0., 0., 1.]);
            assert_eq!(rule.transition(0, 4, true), 1.);
            assert_eq!(rule.transition(0, 0, false), 0.);
        }
    }
}
