from study import *
from collections import Counter

pol=Policy("O");pin=read(OUT/"protocol.json")["frozen"]["old_search"]
pol.exe=assets.verify(pin);source={(j["seed"],len(j["prefix"])):j for j,f in roots("dev",32)}
counts=Counter()
for p in sorted((LOG/"costs"/"O").glob("*.gz")):
    targets=[r for r in load(p)["rows"] if (r["world"],r["entry_step"]) in source]
    if not targets:break
    actual=pol.sim([source[r["world"],r["entry_step"]] for r in targets])
    for r,w in zip(targets,actual):
        f,=w["settled"]
        assert [r[k] for k in ("hp","win","potions","actions")]==[f[k] for k in ("hp","win","potions","actions")]
        picked=[(m["step"],m["options"][m["chosen"]]["actions"]) for m in r["menus"] if "chosen" in m]
        reference=[(m["step"],m["options"][m["chosen"]]["actions"]) for m in w["search_log"] if "chosen" in m]
        assert picked==reference
        counts.update(fights=1,executed_plans=len(reference),actions=len(f["actions"]))
dump(OUT/"legacy-parity.json",dict(worlds=32,counts=counts,pinned=pin,measured=pol.conf["binary"]))
