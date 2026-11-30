"""Expose FW5's exact state/action subexpressions for separate timing."""
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text(encoding="utf8")
start=s.index("    let r=&o.run;")
action=s.index("    let actions=menu.iter().enumerate().map(|(i,a)|{")
end=s.index("    }).collect();",action)
state=s[start:s.index("    let Menu::Run(menu)",start)]
head=s[:s.index("pub fn encode(")]
a=s[action:end].split(".map(|(i,a)|{",1)[1]
p.with_name("split.inc").write_text(head+"pub fn state(o:&Observation)->Vec<u16>{\n"+state+"s\n}\n"+
"pub fn action(o:&Observation,targets:&[Option<usize>],i:usize)->Vec<u16>{\nlet targets=Some(targets);let r=&o.run;let belt=o.combat.as_ref().map_or(&r.potions,|b|&b.potions);let Menu::Run(menu)=&o.bindings else {unreachable!()};let a=&menu[i];"+a+"\n}",encoding="utf8")
