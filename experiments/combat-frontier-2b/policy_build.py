from suffix_build import *
def policy(tag):
    s=derive(tag).decode()
    idx=s.index('    let mut quotes=vec![vec![];idx.len()];',s.index('fn pulse('))
    end=s.index('    let penalty=',idx)
    s=s[:idx]+'''    let mut log8=vec![];
    let Some(rolls)=trials8(root,v,plans,&idx,&idx,&mut books,num("pilot"),salt,33,opt,&mut steps,&mut log8)else{
        return fail("pilot_gap",steps)
    };
'''+s[end:]
    idx=s.index('        let mut recap=vec![];',s.index('fn pulse('))
    end=s.index('        let net=',idx)
    s=s[:idx]+'''        let (g,e)=delta(&rolls[k],&rolls[0],par("win"));
        let recap=delta(&rolls[k],&rolls[0],0.);
'''+s[end:]
    s=once(s,'trials_fr(root,v,plans,&[best,challenger],num("confirm"),salt,34,&mut steps)',
       'trials8(root,v,plans,&idx,&[best,challenger],&mut books,num("confirm"),salt,34,opt,&mut steps,&mut log8)')
    s=once(s,'"hits":hits,\n        "quotes":quotes,','"alloc":log8,')
    return s.encode()+b'\n'+(X/'policy.rs').read_bytes()
if __name__=='__main__':make('g8',look=policy)
