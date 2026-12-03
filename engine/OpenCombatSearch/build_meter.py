"""Transition-matched sensitivity binary, compiled separately from all five sealed deployments."""

from build_observer import DEST, compile_engine, replace, shutil

METER = DEST.with_name("rep12a1-meter-v1")
if __name__ == "__main__":
    engine = METER / "engine"
    shutil.copytree(DEST / "engine", engine, dirs_exist_ok=False)
    p = engine / "Cargo.toml"
    p.write_text(replace(p.read_text(), 'name="rep12a1"', 'name="rep12a1_meter"'))
    p = engine / "src/bin/collect.rs"
    s = p.read_text()
    marker = next(
        q
        for q in (
            "open_plan(&d,a,f,r,net,&ranked,salt,32)",
            "open_plan(&d, a, f, r, net, &ranked, salt, 32)",
        )
        if q in s
    )
    p.write_text(
        replace(
            s,
            marker,
            'open_plan(&d,a,f,r,net,&ranked,salt,job["transition_limit"].as_u64().unwrap_or(32).clamp(1,32) as usize)',
        )
    )
    compile_engine(METER, "rep12a1_meter")
