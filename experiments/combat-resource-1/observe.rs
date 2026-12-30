// Diagnostic only. No new decision is submitted from the panel or the holdout.
// External condition is never passed to this interface. New planning tickets
// here are separately salted and are never accessed by discover/confirm.
fn diagnostic(root:&Driver,v:View,step:usize,plans:&[Plan],a:usize,out:&[Vec<i32>],book:&[Vec<Trail>],
    salt:u64,s:&Value,path:&[usize])->Value{
    let mut panel=vec![];
    for row in s["variants"].as_array().unwrap(){
        let mut p=path.to_vec();let mut memory=Memory::default();
        if s["mode"]=="panel"{
            assert_eq!(row["mode"],"scan");
            let begin=std::time::Instant::now();
            let mut record=resolve(root,v,step,plans,a,out,book,salt,row,&mut memory,&mut p).unwrap();
            assert!(p==path&&memory.pending.is_empty());
            record["ns"]=json!(begin.elapsed().as_nanos() as u64);
            panel.push(record);
        }else{
            assert_eq!(s["mode"],"study");
            let mut grid=vec![];let mut steps=0;
            let (b,uses)=if row.is_null(){(a,&[][..])}else{
                let j=row["b"].as_u64().unwrap()as usize;
                assert!(row["a"]==a&&row["aa"]==json!(plans[a].path)&&row["bb"]==json!(plans[j].path));
                (j,row["uses"].as_array().unwrap().as_slice())
            };
            let cells=[(&plans[a],&[][..]),(&plans[b],&[][..]),(&plans[a],uses),(&plans[b],uses)];
            for k in 0..16{
                let Some(g)=quote(root,v,stream(salt,k,0x1df304fc240157e9),&cells,&mut steps)else{break};
                grid.push(g);
            }
            panel.push(json!({"steps":steps,"grid":grid}));
        }
    }
    json!({"rows":panel,"phase":"diagnostic","committed":path})
}
