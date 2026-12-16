"""Opt-in fixed vitality after native draft, in two private research builds."""
from domain8 import *
from rp_native5 import once,fingerprint,compile_native
from rp_pool5 import put5

STAGE="stage8b"
OLDROOT=SEVENTH/'stage7b'
PROTOCOL="hp999-8-v1"

def extend(s):
    a='    let requested_act ='
    s=once(s,a,'''    let high=q["rp8"]=="hp999-8-v1";
    if !q["rp8"].is_null() && (!high || q["rp7"]!="risk-7-v1" || q["hp"]!="full" ||
        q["rp5_no_manual"]!=true || q["tp8_natural"]==true || q["terminal"]==true ||
        q["rp6"].is_null()) {
        return Err("hp999_context");
    }
'''+a)
    a='    let start_hp=match q["hp"].as_str() {'
    s=once(s,a,'''    if high {
        if !risk || rp6.is_null() || rs.max_hp>=999 {return Err("hp999_source");}
        rs.max_hp=999;
        rs.current_hp=999;
    }
'''+a)
    a='    if risk {\n        if !rp6.is_null()'
    return once(s,a,'''    if high {root["rp8"]=json!("hp999-8-v1");}
'''+a)

def build(which,v):
    assert which in ('live','proof') and v.startswith('stage8') and v.isalnum()
    gate(3000000000)
    verify_backend()
    prior=read(OLDROOT/'backend.json')[which]
    folder='source' if which=='live' else 'proof-source'
    src=OLDROOT/folder
    assert fingerprint(src)==prior['output']
    root=JOB/v
    root.mkdir(exist_ok=True)
    t=root/folder
    shutil.copytree(src,t)
    for name in ['outer_build.rs']:
        p=t/'src'/name
        s=p.read_text('utf8')
        s=extend(s)
        p.write_bytes(s.encode())
    after=fingerprint(t)
    assert {k for k,h in after['files'].items() if prior['output']['files'].get(k)!=h}<={'src/outer_build.rs','src/bin/collect.rs'}
    name='rep22_act2_proof' if which=='proof' else 'rep_tp8_pool'
    exe=compile_native(t/'Cargo.toml',name,5,JOB/('target-'+which))
    out=root/exe.name
    assert not out.exists() and fingerprint(t)==after
    shutil.copyfile(exe,out)
    print(put5(root/(which+'.json'),dict(binary=pin(out),base=prior['binary'],
        input=prior['output'],output=after,cargo=pin(t/'Cargo.lock'),patch=sha(HERE/'rp_build8.py'))))

def seal(v):
    root=JOB/v
    a,b=[read(root/(k+'.json')) for k in ('live','proof')]
    for x,folder in zip([a,b],['source','proof-source']):
        assert x['output']==fingerprint(root/folder) and x['patch']==sha(HERE/'rp_build8.py')
        open_pin(x['binary'])
    print(put5(root/'backend.json',dict(collector=a['binary'],proof3=b['binary'],live=a,proof=b)))

if __name__=='__main__':
    k,v=sys.argv[1:]
    seal(v) if k=='seal' else build(k,v)
