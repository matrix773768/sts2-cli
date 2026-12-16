"""Restore the root intervention across recursive local chance requests. No new RNG assignment."""
from rp_carrybuild7 import *
ORIGINAL=CARRY
VERSION7='stage7carry2'

def revise():
    gate(1800000000)
    verify_backend()
    old=JOB/ORIGINAL
    root=JOB/VERSION7
    refs=read(old/'backend.json')
    prior=refs['live']
    assert fingerprint(old/'source')==prior['output']
    src=root/'source'
    shutil.copytree(old/'source',src)
    p=src/'src/bin/collect.rs'
    needle='            let step_result = if stop_c && combat {'
    addition='''            if !combat && job["rp2_draw"].get(2).and_then(Value::as_str)==Some("post-queen-full-7")
                && v.run.act==3 && v.run.phase=="MapChoice" {
                spire_engine::outer_build::rp2_arm(job);
            }
'''
    p.write_bytes(once(p.read_text('utf8'),needle,addition+needle).encode())
    after=fingerprint(src)
    assert {k for k,h in after['files'].items() if prior['output']['files'].get(k)!=h}=={'src/bin/collect.rs'}
    exe=compile_native(src/'Cargo.toml','rep_tp8_pool',3,JOB/'target-live')
    out=root/exe.name
    assert not out.exists() and fingerprint(src)==after
    shutil.copyfile(exe,out)
    open_pin(refs['proof3'])
    print(put5(root/'backend.json',dict(collector=pin(out),proof3=refs['proof3'],base=pin(old/'backend.json'),
              input=prior['output'],output=after,patch=sha(HERE/'rp_rearm7.py'))))

if __name__=='__main__':revise()
