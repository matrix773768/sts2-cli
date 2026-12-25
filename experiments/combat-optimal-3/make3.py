from base import *
from compile import compile_fast
def source3(tag):
    code=(X/'kernel.rs').read_text('utf8')
    if tag.startswith('r'):
        code=code[:code.index('fn hands(')]+code[code.index('#[derive(Copy,Clone,Debug,Default,Hash'):code.index('// hex digits')]+(X/'reverse.rs').read_text('utf8')
    return code.replace('N:usize=8','N:usize='+tag[1:])
def make(tag):
    f=K/f'build/{tag}.rs';put(f,source3(tag).encode())
    compile_fast(tag,str(f.with_suffix('')))
if __name__=='__main__':make(sys.argv[1])
