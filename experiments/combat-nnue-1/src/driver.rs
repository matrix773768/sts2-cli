fn check_decisions(t: &Data10<'_>) {
    for ((s, d), f) in &t.plan {
        let mut k = format!("{}:{}:{}", s.h, s.b, s.r);
        for (j, b) in s.x.iter().enumerate() {
            if *b > 0 {
                k.push_str(&format!(":{j}-{b}"));
            }
        }
        println!("D {k} {d} {} {} {}", f.path, f.len, f.spent);
    }
}
pub(super) fn execute() {
    let args: Vec<String> = std::env::args().collect();
    if args[1] == "simulate" {
        examples(
            args[2].parse().unwrap(),
            args[3].parse().unwrap(),
            &args[4],
            args[5].parse().unwrap(),
        );
        return;
    }
    let mut head = Head::load(&args[1], b'P');
    let mut legacy = None;
    for line in io::stdin().lock().lines() {
        let text = line.unwrap();
        let mut x = text.split_whitespace();
        let cmd = x.next().unwrap();
        if cmd == "old" {
            legacy = Some(Legacy::load(&mut x));
        } else {
            let g = load_game(&mut x);
            g.check_table(SCHEMA).unwrap();
            let s = read_state(&mut x);
            assert!(s.x[121] == 0 || s.x[120] > 0 && s.x[120] <= s.x[121]);
            let flags: usize = num(&mut x);
            let at = Instant::now();
            let static_part = begin(&g, &s);
            let mut a = [0.; 357];
            a[..40].copy_from_slice(&static_part);
            let ctx = head.context(&a);
            let mut net = Net {
                head,
                ctx,
                check: flags & 2 > 0,
                prune: flags & 1 == 0,
                legacy: legacy.take(),
            };
            match cmd {
                "expand" => expand_resources(&net, &g, s),
                "features" => dump(&net, &g, s, &mut x),
                "price" => run(&net, cmd, &g, s, &mut x),
                _ => panic!("unsupported operation"),
            }
            legacy = net.legacy.take();
            head = net.head;
            println!(
                "Z {} {} {} {}",
                at.elapsed().as_nanos(),
                std::mem::size_of::<Carry>(),
                std::mem::size_of::<Front>(),
                std::mem::size_of::<Offer>()
            );
        }
        assert!(x.next().is_none());
        println!("end");
        io::stdout().flush().unwrap();
    }
}
