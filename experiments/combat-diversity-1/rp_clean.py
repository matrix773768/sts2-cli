"""Replay-only listener correction. Ensure earlier donor fights never enter the first observation."""
from rp_compile import *
def build():
    safe();ref=read(B/'witness2.json')
    source=B/ref['dir'];work=B/('fresh'+str(time.time_ns()))
    shutil.copytree(source,work)
    cargo=work/'Cargo.toml';cfg=cargo.read_text();assert cfg.count(source.as_posix())==2
    cargo.write_text(cfg.replace(source.as_posix(),work.as_posix()))
    env=work/'src/environment.rs';s=env.read_text(encoding='utf8')
    key='rs.enter_room(Room::new(RoomType::Boss));'
    assert s.count(key)==1
    env.write_text(s.replace(key,'sts2_core::cd1_take();\n        '+key),encoding='utf8')
    program=work/'src/bin/witness.rs';s=program.read_text(encoding='utf8')
    key='for (t,x) in q["tape"].as_array().unwrap().iter().enumerate(){'
    assert s.count(key)==1
    program.write_text(s.replace(key,'if q["opening_only"]==true{return json!({"first":first,"root":root})}\n    '+key),encoding='utf8')
    files=compile_rs(work,['witness'],B/'observed3')
    print(put(B/'witness3.json',dict(parent=pin(B/'witness2.json'),env=sha(env),program=sha(program),dir=work.name,binary=files['witness'])))
if __name__=='__main__':build()
