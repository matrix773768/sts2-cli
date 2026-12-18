"""Offline listener for already logged menu paths. Never execute the reveal/end edge."""
from rp_compile import *
def main():
    safe();p=B/'ready-witness.json'
    original=B/read(p)['dir'];work=B/('paths'+str(time.time_ns()));shutil.copytree(original,work)
    cfg=work/'Cargo.toml';s=cfg.read_text();assert s.count(original.as_posix())==2
    cfg.write_text(s.replace(original.as_posix(),work.as_posix()))
    prog=work/'src/bin/witness.rs';s=prog.read_text('utf8')
    token='cards.push(json!([i,c.kind,c.level,c.card_type]));'
    assert s.count(token)==1
    s=s.replace('    let mut cards=vec![];\n    let path=seq.as_array()', '''    let mut cards=vec![];
    let mut gains=Vec::<(usize,String)>::new();
    let path=seq.as_array()''')
    assert 'let mut gains' in s
    s=s.replace(token,'''let board=v.combat.unwrap();
            cards.push(json!([i,c.kind,c.level,c.card_type,board.block,board.energy,gains]));''')
    s=s.replace('        sts2_core::REP12_OPEN.with(|b|b.set(true));','''        cd1_take();
        sts2_core::REP12_OPEN.with(|b|b.set(true));''')
    s=s.replace('        if let Ok(Ok(next))=moved', '''        for line in cd1_take(){if line.starts_with("block "){gains.push((i,line));}}
        if let Ok(Ok(next))=moved''')
    assert 'if i+1==path.len(){break}' in s and 'gains.push' in s
    prog.write_text(s,encoding='utf8')
    bins=compile_rs(work,['witness'],B/'path-engine')
    print(put(B/'paths.json',dict(prior=pin(p),dir=work.name,binary=bins['witness'],program=sha(prog))))
if __name__=='__main__':main()
