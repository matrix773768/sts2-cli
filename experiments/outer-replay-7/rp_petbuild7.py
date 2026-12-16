"""Factorial HP and Wuppy control on identical second-Boss map moves."""
from rp_rearm7 import *
PET='stage7pet'
def change(text):
    text=once(text,'Cell<Option<(u64,u64,bool)>>','Cell<Option<(u64,u64,u8)>>')
    text=once(text,'v.get(2).and_then(Value::as_str)==Some("post-queen-full-7")',
        '''match v.get(2).and_then(Value::as_str) {
            None=>0, Some("post-queen-full-7")=>1, Some("wuppy-only-7")=>2, Some("wuppy-and-full-7")=>3, _=>panic!("unknown control")
        }''')
    text=once(text,'if restore_hp && origin<floor','if restore_hp!=0 && origin<floor')
    text=once(text,'            rs.current_hp=rs.max_hp;', '''            if restore_hp&1==1 {rs.current_hp=rs.max_hp;}
            if restore_hp&2==2 {
                let id=sts2_core::RelicId::Wuppy;
                assert!(rs.owns_active_relic(id));
                assert_eq!(rs.wuppy_max_hp(),60);
                assert_eq!(rs.relic_counters.get(&id),Some(&0));
                rs.relic_counters.insert(id,60);
            }''')
    return text

def extend_pet(which):
    gate(1200000000)
    assert which in ('live','proof')
    verify_backend()
    root=JOB/PET
    old=JOB/(VERSION7 if which=='live' else ORIGINAL)
    folder='source' if which=='live' else 'proof-source'
    data=read(old/'backend.json')
    before=data['output'] if which=='live' else data['proof']['output']
    assert fingerprint(old/folder)==before
    src=root/folder
    shutil.copytree(old/folder,src)
    p=src/'src/outer_build.rs'
    p.write_bytes(change(p.read_text('utf8')).encode())
    if which=='live':
        p=src/'src/bin/collect.rs'
        p.write_bytes(once(p.read_text('utf8'),'job["rp2_draw"].get(2).and_then(Value::as_str)==Some("post-queen-full-7")',
            'job["rp2_draw"].get(2).is_some()').encode())
    after=fingerprint(src)
    assert {k for k,h in after['files'].items() if before['files'].get(k)!=h}<=set(['src/outer_build.rs','src/bin/collect.rs'])
    name='rep22_act2_proof' if which=='proof' else 'rep_tp8_pool'
    exe=compile_native(src/'Cargo.toml',name,4,JOB/('target-'+which))
    out=root/exe.name
    assert not out.exists() and fingerprint(src)==after
    shutil.copyfile(exe,out)
    print(put5(root/(which+'.json'),dict(binary=pin(out),base=pin(old/'backend.json'),output=after,patch=sha(HERE/'rp_petbuild7.py'))))

def package():
    x,y=[read(JOB/PET/(k+'.json')) for k in ('live','proof')]
    for v in x,y:
        open_pin(v['binary'])
        assert v['patch']==sha(HERE/'rp_petbuild7.py')
    print(put5(JOB/PET/'backend.json',dict(collector=x['binary'],proof3=y['binary'],live=x,proof=y)))
if __name__=='__main__':
    if sys.argv[1]=='seal':package()
    else:extend_pet(sys.argv[1])
