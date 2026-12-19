"""Final research collector adds ONLY completed encounter names to the observation."""
from build_or import *
import re
def exposed(t):
    augment(t)
    p=t/'src/bin/collect.rs'
    s=patch(p.read_text('utf8'),'let mut settled=vec![];','let mut settled:Vec<Value>=vec![];')
    s=patch(s,'"nodes":v.map,"rest":v.run.rest_options,','''"nodes":v.map,"rest":v.run.rest_options,
                    "seen":settled.iter().map(|f|json!([f["floor"],f["room"],f["enc"]])).collect::<Vec<_>>(),''')
    p.write_text(s,encoding='utf8')
def tags():
    path=A/'engine-builds/rep12a1-v1/simulation/crates/sts2-core/src/run_room_gen.rs'
    src=path.read_text('utf8')
    out={}
    for e,kind,row in re.findall(r'GenEnc \{ id: "([^"]+)",\s*room: RoomKind::(\w+),[^\n]*?tags: &\[([^\]]*)\]',src):
        out[e]=row.split(', ') if row else []
    out.update(SLITHERING_STRANGLER_NORMAL=['JAXFRUIT','SLIMES'],SNAPPING_JAXFRUIT_NORMAL=['MUSHROOM','JAXFRUIT'])
    assert all(e in out for t in load(U/'initial.json')['tables'].values() for k,z in t['laws'].items()
               if k in ('Normal','Weak','Elite','Boss') for e in z)
    return dict(sha=digest(path),tags=out)
if __name__=='__main__':
    guard()
    put(U/'tags.json',tags())
    v=U/'legal'
    put(v/'start.json',T)
    od.build(v,exposed)
