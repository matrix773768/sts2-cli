"""Install the C-only practice adapter in a separately reassembled build."""
import subprocess
import sys
from pathlib import Path
from prepare import HERE

source, dest=map(lambda p:Path(p).resolve(),sys.argv[1:])
subprocess.run([sys.executable,'-B',HERE/'prepare.py',source,dest],check=True)
src=dest/'spire-engine/src'
with (src/'lib.rs').open('a',encoding='utf8') as f:
    f.write('\n'+(HERE/'practice.inc.rs').read_text(encoding='utf8'))
entry=src/'bin/fw1.rs'
code=entry.read_text(encoding='utf8')
old='let mut env=Environment::new(job.seed);\n    for &i in &job.prefix {let o=env.observe();env.step(&o,i).expect("restore prefix");}'
assert code.count(old)==1
code=code.replace(old,'assert_eq!(job.task,"C");\n    let mut env=spire_engine::fw1_practice(job.seed,&job.prefix,job.rng);')
(src/'bin/practice.rs').write_text(code,encoding='utf8')

