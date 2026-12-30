"""Build just this research target with the local offline GNU toolchain."""
from pathlib import Path
import os, subprocess, sys, shutil, hashlib
E=Path(__file__).resolve().parent
R=E.parents[1]
D=R/'docs'/E.name
W=R.parent/E.name
TOOL=R.parent/'infra3a-tools/build-rustup/toolchains/stable-x86_64-pc-windows-gnu/bin'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def adapters():
    # Compile historical integer modules without external executables or state files.
    pieces=[]
    for i in (3,4):
        src=(E.parent/f'combat-optimal-{i}'/'kernel.rs').read_text('utf-8-sig')
        src=src[:src.index('fn main()')].replace('//!','//')
        pieces.append('#[allow(dead_code,unused_imports)] mod op'+str(i)+'{\n'+src+"""
pub fn deck_(a:u8)->B{deck(a)}
pub fn hands_(a:u8,f:u8,b:B)->Hands{hands(a,f,b)}
pub struct Tail(Solver);
impl Tail{
 pub fn new(a:u8)->Self{Self(Solver::new(a,3,2))}
 pub fn certify(&mut self,p:super::State)->Option<u32>{
 let z=p.g;
 let g=G{i:z.idx(),h:[p.hp,0],v:[z.v,0],m:z.m,s:z.s,w:z.w,q:[z.q,0],f:z.f};
 let(v,a)=self.0.pick(3,g,p.h,p.b,p.e,p.d,None);
 if v.l==v.u{Some(a.word)}else{None}
 }
}
}
""")
    (W/'adapters.rs').write_text('\n'.join(pieces),'utf8')

def build():
    W.mkdir(exist_ok=True)
    rust=TOOL/'rustc.exe'
    adapters()
    env=dict(os.environ,FRONT_BUILD=str(W.resolve()))
    flags=['--edition=2021','-O','-C','overflow-checks=on']
    if rust.exists():
        env['PATH']=str(TOOL)+os.pathsep+env['PATH']
        flags+=['-C','linker='+str(next(TOOL.parent.rglob('*gcc.exe')))]
    else:rust='rustc'
    if shutil.disk_usage(W).free < 75_000_000_000:raise RuntimeError('disk')
    subprocess.run([rust,*flags,E/'front.rs','-o',W/'front.exe'],check=True,env=env)
    print(sha(W/'front.exe'))
if __name__=='__main__':build()
