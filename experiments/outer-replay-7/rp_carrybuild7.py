"""Dedicated Queen-to-Test-Subject control. The optional intervention does not reset RNG."""
from rp_build7 import *
CARRY='stage7carry'

def patch(s):
    s=once(s,'static RP2: std::cell::Cell<Option<(u64,u64)>>','static RP2: std::cell::Cell<Option<(u64,u64,bool)>>')
    s=once(s,'(v[0].as_u64().unwrap(),v[1].as_u64().unwrap())',
           '(v[0].as_u64().unwrap(),v[1].as_u64().unwrap(),v.get(2).and_then(Value::as_str)==Some("post-queen-full-7"))')
    s=once(s,'RP2.with(|r| if let Some((origin,key))=r.get() {',
        '''RP2.with(|r| if let Some((origin,key,restore_hp))=r.get() {
        if restore_hp && origin<floor && env.rm.run_state.awaiting_second_boss() {
            let rs=&mut env.rm.run_state;
            assert_eq!(rs.act_index,3);
            assert_eq!(rs.generated_rooms[2].boss_id,"QUEEN_BOSS");
            assert_eq!(rs.generated_rooms[2].second_boss_id,Some("TEST_SUBJECT_BOSS"));
            assert!(rs.current_hp>0 && rs.current_hp<=rs.max_hp);
            rs.current_hp=rs.max_hp;
        }''')
    return s

def run(which,version):
    gate(1800000000)
    assert which in ('proof','live') and version.startswith('stage7carry') and version.isalnum()
    verify_backend()
    root=JOB/version
    folder='source' if which=='live' else 'proof-source'
    ref=read(JOB/STAGE/'backend.json')[which]
    original=JOB/STAGE/folder
    assert fingerprint(original)==ref['output']
    src=root/folder
    shutil.copytree(original,src)
    p=src/'src/outer_build.rs'
    p.write_bytes(patch(p.read_text('utf8')).encode())
    after=fingerprint(src)
    assert {k for k,h in after['files'].items() if ref['output']['files'].get(k)!=h}=={'src/outer_build.rs'}
    name='rep22_act2_proof' if which=='proof' else 'rep_tp8_pool'
    exe=compile_native(src/'Cargo.toml',name,4,JOB/('target-'+which))
    out=root/exe.name
    assert not out.exists() and fingerprint(src)==after
    shutil.copyfile(exe,out)
    print(put5(root/(which+'.json'),dict(binary=pin(out),base=ref['binary'],input=ref['output'],output=after,
        patch=sha(HERE/'rp_carrybuild7.py'))))

def finalize(v):
    a,b=[read(JOB/v/(which+'.json')) for which in ('live','proof')]
    for x,folder in zip([a,b],['source','proof-source']):
        assert x['output']==fingerprint(JOB/v/folder) and x['patch']==sha(HERE/'rp_carrybuild7.py')
        open_pin(x['binary'])
    print(put5(JOB/v/'backend.json',dict(collector=a['binary'],proof3=b['binary'],live=a,proof=b)))
if __name__=='__main__':
    k,v=sys.argv[1:]
    finalize(v) if k=='seal' else run(k,v)
