// Offers contain public bindings and a ranking from the already-computed U5313 output.
// A condition tape remains inside its independent cloned driver.
#[allow(clippy::too_many_arguments)]
fn first_action_request(
    a: &Assets, f: &Features, r: &Rules, net: &Policy, job: &Value, root: &Driver,
    public: View<'_>, fallback: usize, ranked: &[usize], decisions: &[Value],
    log: &Value, probe: bool,
) -> usize {
    assert!(!HIST_ENABLED.with(|flag| flag.get()), "first-action study is first-act only");
    assert!(public.run.act == 1 && public.combat.is_some());
    let menu = all_ranked(public, ranked);
    assert!(menu.contains(&fallback));
    let bindings: Vec<_> = menu.iter().map(|&index| {
        assert!(public.masked != Some(index));
        json!([index, audit_binding(public, index)])
    }).collect();
    let tape: Vec<_> = decisions.iter().map(|row| row[1].as_u64().unwrap()).collect();
    let request = json!({"first_offer": {
        "bindings": bindings, "actor": fallback, "tape": tape, "board": public.combat,
        "masked": public.masked, "deck": public.run.deck, "prefixes": log["prefixes"],
        "stats": log["stats"], "turn": log["turn"]
    }});
    let send = |message: &Value| {
        println!("{}", message);
        std::io::stdout().flush().unwrap();
        let mut line = String::new();
        std::io::stdin().read_line(&mut line).unwrap();
        serde_json::from_str::<Value>(line.trim()).expect("first-action reply")
    };
    let config = send(&request);
    if config.is_null() {
        return fallback;
    }
    let actions: Vec<usize> = serde_json::from_value(config["actions"].clone()).unwrap();
    let keys: Vec<u64> = serde_json::from_value(config["keys"].clone()).unwrap();
    let maximum = if probe { menu.len() } else { 4 };
    assert!((1..=maximum).contains(&actions.len()) && actions.first()==Some(&fallback));
    assert!(actions.iter().enumerate().all(|(i,x)|menu.contains(x) && !actions[..i].contains(x)));
    assert!((1..=16).contains(&keys.len()));
    assert!(keys.iter().enumerate().all(|(i,x)|!keys[..i].contains(x)));
    let samples: Vec<_> = actions.iter().map(|&first| {
        json!({"action":first, "rows":cache_samples(a,f,r,net,job,root,public,first,&keys)})
    }).collect();
    let response = send(&json!({"first_quotes":samples}));
    if probe || response.is_null() {
        return fallback;
    }
    let actual = response.as_u64().unwrap() as usize;
    assert!(actions.contains(&actual) && public.masked != Some(actual));
    actual
}
