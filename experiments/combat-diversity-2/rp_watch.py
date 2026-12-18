"""Rebuild the verified read-only observer using the CD2 pre-map adapter."""
from rp_compile import *
def main():
    safe();prior=V/'build/witness3.json';ref=read(prior)
    root=V/'build'/ref['dir']
    assert ref['program']==sha(root/'src/bin/witness.rs') and ref['env']==sha(root/'src/environment.rs')
    dest=B/('watch'+str(time.time_ns()));shutil.copytree(root,dest)
    cfg=dest/'Cargo.toml';s=cfg.read_text();assert s.count(root.as_posix())==2
    cfg.write_text(s.replace(root.as_posix(),dest.as_posix()))
    path=dest/'src/environment.rs';raw=path.read_text('utf8')
    code=raw[:raw.index('// Appended only to isolated copies')]+(D1/'entry.rs').read_text('utf8')
    code=code.replace('/* CD2_RESET */','sts2_core::cd1_take();').replace('let raw=a.as_u64()', 'Self::reset_tap();let raw=a.as_u64()')
    code=code.replace('if let Some(h)=hit{Self::reset_tap();return h}', 'drop(hit);')
    assert code.count('Self::reset_tap();')==2
    path.write_text(code,encoding='utf8')
    files=compile_rs(dest,['witness'],B/'observer')
    print(put(B/'witness.json',dict(parent=pin(prior),dir=dest.name,env=sha(path),binary=files['witness'])))
if __name__=='__main__':main()
