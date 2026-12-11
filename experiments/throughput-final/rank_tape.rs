// Diagnostic stream only. A recorded branch order is valid only inside the
// same fight replay. The independent historical FULL digest is checked outside.
type Order = (usize, Option<usize>, Vec<usize>);

enum Tape {
    Off,
    Capture(Vec<Order>),
    Replay(std::collections::VecDeque<Order>),
}

thread_local! {
    static TAPE: std::cell::RefCell<Tape> = const { std::cell::RefCell::new(Tape::Off) };
}

pub fn begin(spec: &serde_json::Value) {
    TAPE.with_borrow_mut(|tape| {
        assert!(matches!(tape, Tape::Off));
        *tape = if spec == "capture" {
            Tape::Capture(Vec::new())
        } else {
            Tape::Replay(serde_json::from_value(spec.clone()).expect("recorded branch orders"))
        };
    });
}

pub fn next(count: usize, masked: Option<usize>) -> Option<Vec<usize>> {
    TAPE.with_borrow_mut(|tape| {
        if let Tape::Replay(orders) = tape {
            let (n, m, order) = orders.pop_front().expect("unexpected speculative actor call");
            assert_eq!((n, m), (count, masked));
            assert!(order.iter().all(|&i| i < count && Some(i) != masked));
            Some(order)
        } else {
            None
        }
    })
}

pub fn record(count: usize, masked: Option<usize>, order: &[usize]) {
    TAPE.with_borrow_mut(|tape| {
        if let Tape::Capture(orders) = tape {
            orders.push((count, masked, order.to_vec()));
        }
    });
}

pub fn finish() -> serde_json::Value {
    TAPE.with_borrow_mut(|tape| match std::mem::replace(tape, Tape::Off) {
        Tape::Capture(orders) => serde_json::json!(orders),
        Tape::Replay(orders) => {
            assert!(orders.is_empty(), "unconsumed branch orders");
            serde_json::Value::Null
        }
        Tape::Off => panic!("inactive diagnostic"),
    })
}
