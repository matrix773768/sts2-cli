from site6 import *
from build5 import compile5,once
def build(tag):
    pins();guard()
    d=OUT/'build'/tag;d.mkdir(parents=True)
    src5=R5/'build/proto'
    for n in ['definitions5.rs','facts5.rs','online5.rs']:save(d/n,(src5/n).read_bytes())
    src=(src5/'serve.rs').read_text('utf8')
    # Module-private visibility only. Share the exact continuation recurrence.
    a=src.index('pub struct Meter {',src.index('mod proof5 {'))
    b=src.index('}',a)
    import re
    src=src[:a]+re.sub(r'(\w+):u(64|128)',r'pub \1:u\2',src[a:b])+src[b:]
    src=once(src,'    fn solve(&mut self,g:&Game,key:Node)->Band','    pub fn solve(&mut self,g:&Game,key:Node)->Band')
    files=['bounds6.rs','bridge6.rs']
    src=once(src,'pub(super) fn execute(){','\n'.join((HOME/f).read_text('utf8')for f in files)+'\npub(super) fn execute(){')
    src=once(src,'let mut controller=None;','let mut controller6=None;let mut controller=None;')
    src=once(src,'"end5"=>end5','''"game6"=>execute6(&g,initial,&net,&mut x),
            "native6"=>native6(&g,initial,&net,&mut x,&mut controller6),
            "end5"=>end5''')
    save(d/'serve.rs',src.encode())
    at=elapsed()
    cmd=compile5(d,'compile',['--cfg','full','--extern','combat_math_engine='+str(LIB),'serve.rs','-o','serve.exe'])
    meta=dict(cmd=cmd,sha=digest(d/'serve.exe'),lib=digest(LIB),parent=digest(src5/'serve.rs'),new={f:digest(HOME/f)for f in files},source=digest(d/'serve.rs'),seconds=elapsed()-at)
    save(d/'meta.json',meta);print(tag,meta['sha'],meta['seconds'])
if __name__=='__main__':build(sys.argv[1])
