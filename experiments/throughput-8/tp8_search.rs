use std::sync::OnceLock;

#[derive(Clone, Copy, PartialEq, Eq)]
pub enum Arm {
    Reference,
    O64,
    EarlyC32,
    O32,
}

pub fn arm() -> Arm {
    static ARM: OnceLock<Arm> = OnceLock::new();
    *ARM.get_or_init(|| match std::env::var("TP8_ARM").as_deref() {
        Err(_) | Ok("o96") => Arm::Reference,
        Ok("o64") => Arm::O64,
        Ok("early-c32") => Arm::EarlyC32,
        Ok("o32") => Arm::O32,
        Ok(_) => panic!("unknown THROUGHPUT-8 arm"),
    })
}

pub fn audit() -> bool {
    static AUDIT: OnceLock<bool> = OnceLock::new();
    *AUDIT.get_or_init(|| std::env::var("TP8_AUDIT").as_deref() == Ok("1"))
}

pub fn budget(arm: Arm, original: usize) -> usize {
    match arm {
        Arm::O64 => 64,
        Arm::O32 => 32,
        Arm::Reference | Arm::EarlyC32 => original,
    }
}

pub fn checkpoint(eligible: bool, transitions: usize, endpoints: usize, stop: &str) -> bool {
    eligible && transitions == 32 && endpoints == 0 && matches!(stop, "unknown_draw" | "mechanism_rng")
}
