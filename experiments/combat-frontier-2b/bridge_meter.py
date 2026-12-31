"""Timestamp the survey per action and the whole POR draw per action/column in a separate binary."""
from policy_build import *
def clock_source(tag):
    s=policy('g8').decode()
    orig=(OUT/'build/g8/look10.rs').read_bytes()
    assert s.encode()==orig
    s=once(s,'    let mut books=vec![];', '''    POR_TIMES.with(|x|x.borrow_mut().clear());
    let mut books=vec![];
    let mut fees=Vec::new();''')
    s=once(s,'        let Some(c)=survey6(','''        let survey_timer=std::time::Instant::now();
        let scanned=steps;
        let Some(c)=survey6(''')
    s=once(s,'        books.push(c)','''        fees.push((i,survey_timer.elapsed().as_nanos() as u64,steps-scanned));
        books.push(c)''')
    s=once(s,'"alloc":log8,','''"meter":[fees,POR_TIMES.with(|v|std::mem::take(&mut *v.borrow_mut()))],"alloc":log8,''')
    i=s.index('fn trials_fr(');j=s.index('fn reason(',i)
    sub=s[i:j]
    sub=once(sub,'    for k in 0..count{','''    for k in 0..count{
        let stamp=std::time::Instant::now();
        let start=*steps;''')
    sub=once(sub,'        por::forget();','''        por::forget();
        if idx.len()==1 && (id==33||id==34){
            let ns=stamp.elapsed().as_nanos() as u64;
            POR_TIMES.with(|x|x.borrow_mut().push((id,idx[0],k,ns,*steps-start)))
        }''')
    return (s[:i]+sub+s[j:]+'''
thread_local!{
    static POR_TIMES:std::cell::RefCell<Vec<(u64,usize,usize,u64,usize)>>=std::cell::RefCell::new(Vec::new());
}
''').encode()
if __name__=='__main__':make('g8_meter',look=clock_source)
