/// One instrumented choice among the current live candidates. Inactive on true runs.
pub mod engine_chance {
    use std::cell::RefCell;
    #[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
    pub enum Kind { AliveTarget, GeneratedAttack }
    struct Tape { prefix: Vec<usize>, consumed: usize, missing: Option<(Kind,usize)> }
    thread_local! { static TAPE: RefCell<Option<Tape>> = const { RefCell::new(None) }; }
    pub fn select(kind:Kind, width:usize)->Option<usize>{
        TAPE.with(|cell|{
            let mut borrow=cell.borrow_mut();let tape=borrow.as_mut()?;
            let index=tape.prefix.get(tape.consumed).copied().unwrap_or_else(||{
                tape.missing.get_or_insert((kind,width));0
            });
            tape.consumed+=1;assert!(index<width);Some(index)
        })
    }
    pub fn replay<T>(prefix:&[usize], apply:impl FnOnce()->T)->(T,Option<(Kind,usize)>){
        struct Reset;
        impl Drop for Reset {fn drop(&mut self){TAPE.with(|c|*c.borrow_mut()=None)}}
        TAPE.with(|c|assert!(c.replace(Some(Tape{prefix:prefix.to_vec(),consumed:0,missing:None})).is_none()));
        let _reset=Reset;
        let value=apply();(value,TAPE.with(|c|c.borrow().as_ref().unwrap().missing))
    }
}
