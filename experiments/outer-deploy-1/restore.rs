// Replay exactly the recorded prefix. The final map action stops in the builder,
 // before constructing combat, shuffling, starting powers, or a new decision.
fn od_restore(mut d:Driver,path:&[Value])->Value{
    use spire_engine::environment::{od_begin,od_take,OdStop};
    let mut f=d.observe();
    for (step,a) in path.iter().enumerate(){
        let n=a.as_u64().unwrap() as usize;
        let i=(0..f.view().menu.len()).find(|&i|f.native_index(i)==Some(n)).unwrap();
        if step+1==path.len(){
            assert!(f.view().combat.is_none());
            od_begin(true);
            let stopped=std::panic::catch_unwind(std::panic::AssertUnwindSafe(||d.step(&f,i)));
            assert!(matches!(stopped,Err(ref e) if e.is::<OdStop>()));
            return od_take().unwrap()
        }
        f=d.step(&f,i).unwrap();
    }
    panic!("empty entrance prefix")
}
