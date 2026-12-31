// Estimate incremental tactical value by physically playing a policy, without
// assuming its approximate long-term cost is on an absolute HP scale.
fn trials8(root:&Driver,v:View,plans:&[Plan],idx:&[usize],selection:&[usize],
    books:&mut [Atlas],n:usize,salt:u64,id:u64,opt:&Value,steps:&mut usize,trace:&mut Vec<Value>)
    ->Option<Vec<Vec<i32>>>{
    let mode=opt["mode"].as_str()?;
    let mut out=vec![];
    for &i in selection{
        let pos=idx.iter().position(|&j|j==i)?;
        let k=if mode=="shared"{0}else{pos};
        let atlas=&mut books[k];
        let book=if mode=="flat"{&mut atlas.uniform}else{&mut atlas.book};
        book.scale=if mode=="plain"{0}else{opt["scale"].as_i64()? as i32};
        let use_targets=matches!(mode,"own"|"shared");
        if use_targets{assert!(por::combo::attach(atlas.areas.take()).is_none())}
        let before=[book.count,book.raised,book.lowered];
        assert!(por::combo::install(Some(std::mem::take(book))).is_none());
        let result=trials_fr(root,v,plans,&[i],n,salt,id,steps);
        *book=por::combo::install(None).unwrap();
        let after=[book.count-before[0],book.raised-before[1],book.lowered-before[2]];
        let mut focus=[0;4];
        if use_targets{
            atlas.areas=por::combo::attach(None);
            if let Some(s)=atlas.areas.as_mut(){focus=s.usage;s.usage=[0;4]}
        }
        por::forget();
        trace.push(json!([id,i,k,after,focus]));
        out.push(result?.pop()?);
    }
    Some(out)
}
