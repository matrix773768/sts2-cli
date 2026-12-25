from kbuild25 import *
def adapt_pool(src,profile):
    overlay(src,False)
    f=src/'src/bin/rep4a1.rs'
    t=edit(f.read_text('utf8'),'#[global_allocator]\nstatic ALLOCATOR: System = System;', (H/'pool.rs').read_text('utf8'))
    f.write_text(t,'utf8')
    f=src/'src/bin/collect.rs'
    s=edit(f.read_text('utf8'),'let mut bench=kernel::Tape::new','crate::reuse(k&4!=0);let mut bench=kernel::Tape::new')
    s=edit(s,'front::COLLIDE.with(|x|x.set(false));','crate::reuse(false);front::COLLIDE.with(|x|x.set(false));')
    f.write_text(s,'utf8')
if __name__=='__main__':build(OUT,sys.argv[1],adapt_pool)
