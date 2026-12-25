from base import *
from compile import compile_fast
def make(tag):
    code=(X/'kernel.rs').read_text('utf8')
    if tag=='k1':return compile_fast(tag,'kernel')
    if tag=='k2':code=code.replace('N:usize=8','N:usize=16')
    else:
        code=code[:code.index('fn hands(')]+code[code.index('#[derive(Copy,Clone,Debug,Default,Hash'):code.index('// S0 S1 B0')]
        code=code.replace('N:usize=8','N:usize=16')+(X/'reverse.rs').read_text('utf8')
    f=K/f'build/{tag}.rs';put(f,code.encode())
    compile_fast(tag,str(f.with_suffix('')))
if __name__=='__main__':make(sys.argv[1])
