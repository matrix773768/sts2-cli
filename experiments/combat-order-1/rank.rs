use spire_engine::capacity::model as co_net;
thread_local!{
    static CO_CAPTURE:std::cell::RefCell<Value>=std::cell::RefCell::new(Value::Null);
    static CO_PATHS:std::cell::RefCell<Vec<Value>>=Default::default();
    static CO_ACCOUNT:std::cell::Cell<[u64;5]>=const{std::cell::Cell::new([0;5])};
}
fn co_set(req:&Value){
    CO_CAPTURE.with(|r|*r.borrow_mut()=req.clone());
    CO_PATHS.with(|r|r.borrow_mut().clear());
    CO_ACCOUNT.with(|v|v.set([0;5]));
}
fn co_rank(v:View,p:&Packed,u:&[f32],path:&[usize],preserve:bool)->Vec<usize>{
    let base=ranked_actions(p,u);
    if !co_net::co_active(){return base}
    let trained=co_net::co_logits();
    let mut result=if let Some(z)=&trained{ranked_actions(p,z)}else{base.clone()};
    if preserve && result[0]!=base[0]{
        result.retain(|&k|k!=base[0]);result.insert(0,base[0]);
    }
    CO_ACCOUNT.with(|v|{let mut a=v.get();a[0]+=1;a[1]+=(result!=base) as u64;
        a[2]+=(result[0]!=base[0]) as u64;
        a[3]+=trained.as_ref().map_or(0,|t|usize::from(t!=u)) as u64;
        a[4]+=u.len() as u64;v.set(a);});
    let take=CO_CAPTURE.with(|v|v.borrow().as_array().is_some_and(|a|a.iter().any(|item|{
        let seq=item.as_array().unwrap();seq.len()>path.len() && path.iter().enumerate().all(|(j,&i)|seq[j]==i)
    })));
    if take {
        let rows=co_net::co_rows();
        assert_eq!(rows.len(),u.len());
        let ids:Vec<_>=p.actions.iter().map(|r|r[2] as usize).collect();
        assert!(ids.iter().all(|&i|i<v.menu.len()&&Some(i)!=v.masked));
        let x:Vec<_>=rows.iter().map(|(a,r,b)|(&a[..],r,b)).collect();
        let binds:Vec<_>=ids.iter().map(|&i|audit_binding(v,i)).collect();
        CO_PATHS.with(|c|c.borrow_mut().push(json!({"path":path,"ids":ids,"hidden":x,"mask":v.masked,
             "size":v.menu.len(),"u":u,"a":trained,"order":result,"ref":preserve,"bind":binds})));
    }
    result
}
