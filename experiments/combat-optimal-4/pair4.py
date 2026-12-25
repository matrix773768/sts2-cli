from make4 import *
def source4(tag):
    if tag.startswith('b'):
        return source3('r'+tag[1:]).split('// Linked only')[0]+(X/'pair.rs').read_text('utf8')
    return source3(tag)
def create(tag):
    f=K/f'build/{tag}.rs';put(f,source4(tag).encode())
    compile_fast(tag,str(f.with_suffix('')))
if __name__=='__main__':
    for tag in sys.argv[1:]:create(tag)
