"""Instrument public player HP changes in an independent copy of the simulator."""
import re,shutil
from pathlib import Path
def install(engine,root):
    manifest=engine/"Cargo.toml"
    text=manifest.read_text()
    original=Path(re.search(r'sts2-core=\{path="([^"]+)"',text)[1]).parents[1]
    local=root/"simulation"
    shutil.copytree(original,local,dirs_exist_ok=True)
    manifest.write_text(text.replace(original.as_posix(),local.as_posix()))
    src=local/"crates/sts2-core/src"
    files=("hooks.rs","combat_loop.rs","coop.rs","lib.rs","run_manager.rs","full_run.rs","relic_effects/lizard_tail.rs")
    for name in files:
        f=src/name;s=f.read_text(encoding="utf8")
        head,sep,tail=s.partition("#[cfg(test)]\nmod tests")
        pattern=r'(?m)^(\s*)((?:state|self|combat)\.player\.current_hp)\s*([-+]?=)(?!=)([^;\n]+);'
        def observe(m):
            space,attr,op,rhs=m.groups()
            origin=("heal" if "creature.current_hp" in rhs else "max_hp" if "creatures[idx]" in rhs else
                    "revive" if "revive" in rhs else "hook" if name=="hooks.rs" else "hp_write")
            return (space+"let rep9d_before="+attr+";"+m[0]+space+
                    'if crate::damage_trace::armed() && rep9d_before.max(0)!='+attr+'.max(0) { '+
                    'crate::damage_trace::record("'+origin+'".into(),0,"rep9d_hp".into(),0,0,0,rep9d_before.max(0),'+attr+'.max(0),0); }')
        head,n=re.subn(pattern,observe,head)
        if name in ("lib.rs","hooks.rs","combat_loop.rs"):assert n>=2,(name,n)
        f.write_text(head+sep+tail,encoding="utf8")
