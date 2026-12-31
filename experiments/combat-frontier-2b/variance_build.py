"""Development-only diagnostic, no change to the existing confirmation policy."""
from policy_build import *
def variant(tag):
    s=policy(tag).decode()
    s=once(s,'trials8(root,v,plans,&idx,&idx,&mut books,num("pilot"),salt,33,opt,&mut steps,&mut log8)',
        'grid9(root,v,plans,&idx,&books,num("pilot"),salt,&mut steps,&mut log8)')
    s=once(s,'    let mut log8=vec![];','    assert_eq!(opt["shadow"],true);\n    let mut log8=vec![];')
    return s.encode()+b'\n'+(X/'variance.rs').read_bytes()
if __name__=='__main__':make(sys.argv[1],look=variant)
