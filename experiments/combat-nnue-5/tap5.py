"""Tap only the owed draw count immediately before each draw iteration.
Local build. Drop restores nested calls and publishes the innermost unwind."""
from env5 import *
def supplement(b):
    dst=b/'tap/crates/sts2-core/src/cards.rs'
    if (b/'tap2.json').exists():return
    x=dst.read_text('utf8')
    i=x.index('    for _ in 0..target {',x.index('pub fn draw_for('))
    x=x[:i]+x[i:].replace('for _ in 0..target {','for _ in 0..target {let _n5=crate::Due5((target-moved) as i32);',1)
    dst.write_bytes(x.encode())
    save(b/'tap2.json',dict(cards=digest(dst),tap=digest(HOME/'tap5.py')))
def overlay(b,src):
    ref=LOG/'combat-por-2/run01/build/guarded/simulation'
    dst=b/'tap'
    if (b/'tap.json').exists():return
    files={}
    for f in ref.rglob('*'):
        if not f.is_file():continue
        k=f.relative_to(ref).as_posix();files[k]=save(dst/k,f.read_bytes())
    for f,a,arg in [('lib.rs','while remaining > 0 {','remaining'),('cards.rs','while moved < target {','(target-moved) as i32')]:
        q=dst/'crates/sts2-core/src'/f
        x=q.read_text('utf8')
        assert x.count(a)==1
        x=x.replace(a,a+'let _n5=crate::Due5('+arg+');')
        if f=='lib.rs':x+='''\nthread_local!{pub static PENDING_5: std::cell::Cell<i32>=const{std::cell::Cell::new(-1)};}
pub(crate) struct Due5(pub i32);
impl Drop for Due5{
    fn drop(&mut self){
        if std::thread::panicking(){PENDING_5.with(|v|if v.get()==-1{v.set(self.0)});}
    }
}
'''
        q.write_bytes(x.encode())
    path=src/'Cargo.toml';x=path.read_text('utf8');name=ref.as_posix()
    assert x.count(name)==2
    path.write_bytes(x.replace(name,dst.as_posix()).encode())
    save(b/'tap.json',dict(original=files,code=digest(HOME/'tap5.py'),manifest=digest(path)))
