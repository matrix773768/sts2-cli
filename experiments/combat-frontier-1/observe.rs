// Small audit/serving wrapper. Only the 29 public coordinates enter play.
#[allow(dead_code)]
mod engine {
    include!("front.rs");
    use std::io::Write;
    pub fn serve() {
        let args = std::env::args().skip(1).collect::<Vec<_>>();
        let i = args[0].parse().unwrap();
        let a = args[1].parse().unwrap();
        let end = args[2].parse().unwrap();
        let names = args[3].split(',');
        let mut actors: Vec<_> = names.map(|s| Actor::new(a, s, end)).collect();
        for line in io::stdin().lock().lines() {
            let l = line.unwrap();
            let (s, _) = observation(i, &format!("{l} 0"));
            let mut reply = vec![];
            for policy in &mut actors {
                let (choice, menu) = policy.decide(s);
                let extra = if choice.a.extra { 1 } else { 0 };
                let mut result = format!(
                    "{}:{}:{}:{}:{}:{:.9}",
                    path(choice.a.w),
                    choice.a.pay,
                    choice.a.x,
                    extra,
                    choice.src,
                    choice.q
                );
                if args.len() > 4 {
                    result += &format!(
                        ":{}:{}",
                        menu.iter()
                            .map(|z| path(z.a.w))
                            .collect::<Vec<_>>()
                            .join("."),
                        all(s, false)
                            .iter()
                            .map(|y| format!("{}-{}-{}", path(y.w), y.pay, y.x))
                            .collect::<Vec<_>>()
                            .join(".")
                    );
                }
                reply.push(result)
            }
            println!("{}", reply.join(" "));
            io::stdout().flush().unwrap()
        }
    }
}
fn main() {
    engine::serve()
}
