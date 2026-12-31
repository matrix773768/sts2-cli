from pulse_build import *
def derive(tag):
    base=pulse(tag).decode()
    g=base.index('fn pulse(')
    u=base[g:]
    u=once(u,'    let mut books=vec![];', '''    let base_plans=plans;
    let Some((adapted,guard7))=suffix7(root,v,step,plans,best,salt,opt,&idx,&mut steps)else{
        return fail("closure_gap",steps)
    };
    let plans=adapted.as_slice();
    let mut books=vec![];''')
    u=once(u,'chosen=challenger;status="changed"','chosen=challenger;status="changed";*attempts=num("limit")')
    u=once(u,'if let Some(grid)=trials_fr(root,v,plans,&[best,challenger],num("confirm"),salt,34,&mut steps){','''let trial=(||{
            for i in [best,challenger]{
                confirm7(root,v,step,&base_plans[i],&plans[i],num("confirm"),salt,&mut steps)?;
            }
            trials_fr(root,v,plans,&[best,challenger],num("confirm"),salt,34,&mut steps)
        })();
        if let Some(grid)=trial{''')
    u=once(u,'"committed":plans[chosen].path','"guard7":guard7,"committed":base_plans[chosen].path')
    return (base[:g]+u).encode()+b'\n'+(X/'suffix.rs').read_bytes()
if __name__=='__main__':make('g7b',look=derive)
