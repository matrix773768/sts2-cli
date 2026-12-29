from compileD import *
def variant():
    v=get_inputs()
    s=source('tree9.rs')
    s=once(s,'mod e58;','mod e58;mod draw;')
    s=once(s,'let clock=Instant::now();let (mut d,mut f)=replay(q)?;', '''draw::MODE.with(|f|f.set(q["draw"].as_u64().unwrap_or(0)as u32));
 let clock=Instant::now();let (mut d,mut f)=replay(q)?;''')
    v['tree9.rs']=s
    s=once(source('kernel9.rs'),'pub math:u64','pub share:draw::Share,pub math:u64')
    s=once(s,'pub struct After{','#[derive(Clone)]pub struct After{')
    v['kernel9.rs']=s
    s=source('nativefacts.rs')
    s=s[s.index('fn native_facts('):s.index('fn nrow(')]
    s=once(s,'fn native_facts(', 'fn typed_facts(')
    s=once(s,'tgt:i32)->Facts', 'tgt:i32,pool:&mut Share,hand:&[CardFact],bag:&[(CardFact,usize)],rest:&[Vec<CardFact>;5])->Facts')
    s=s[:s.index('    for (j,key)in')]+'''    for (i,k) in hand.iter().enumerate(){
        pool.add(&mut r,k,0,i as u32+1,1,ar(&mem["retained"]).iter().any(|v|int(v)as usize==i));
    }
    for (c,n)in bag{pool.add(&mut r,c,1,0,*n as i32,false)}
    for (z,x) in rest.iter().enumerate(){
        for (i,k) in x.iter().enumerate(){pool.add(&mut r,k,2+z as u32,i as u32+1,1,false)}
    }
'''+s[s.index('    let q=&z["choice"]'):]
    v['nn9.rs']+='\n'+(HOME/'typed.rs').read_text()+'\n'+s
    v['draw.rs']=(HOME/'draw.rs').read_text()
    s=source('e58.rs')
    s=once(s,'let root=decision(&mut w,','w.share.start();let root=decision(&mut w,')
    s=once(s,'let q=json!({"kind":kind','let q=json!({"reuse":t.w.share.audit(),"kind":kind')
    s=once(s,'let order=por9::choices(&view,&initial,0);','''w.share.set(w.menus as usize,branch);
 let orders=w.share.order(&view,&initial,&[0,1,2]);
 let order=&orders[0];''')
    s=once(s,'por9::choices(&view,&initial,style)[0]','orders[style][0]')
    s=once(s,'for &j in &order','for &j in order')
    s=once(s,'let mut acts=Vec::new();','''let mut cache=Vec::<(Vec<usize>,After,u64)>::new();
 let shared=w.share.on(draw::PREFIX);
 let mut acts=Vec::new();''')
    s=once(s,'let y=edge(w,&cur,&op,None,fee)?;', '''w.share.n[13]+=1;
   let cached=if shared&&style!=0{cache.iter().find(|x|x.0==path)}else{None};
   let y=if let Some((_,saved,charge))=cached{
       w.share.n[14]+=1;w.share.n[15]+=charge;
       if w.share.on(draw::CHECK){
           let gas=w.fuel;let check=edge(w,&cur,&op,None,fee)?;
           assert!(check.pos.s==saved.pos.s&&check.pos.spent==saved.pos.spent&&check.stop==saved.stop
             &&check.law.due==saved.law.due&&check.pos.borrowed==saved.pos.borrowed&&w.fuel==gas+charge);
       }else{w.fuel+=charge}
       saved.clone()
   }else{
       let gas=w.fuel;
       let y=edge(w,&cur,&op,None,fee)?;
       if shared&&cache.len()<24&&style<2{cache.push((path.clone(),y.clone(),w.fuel-gas))}
       y
   };''')
    s=once(s,'let next=por9::choices(&b,&candidates,style)[0];','let next=w.share.order(&b,&candidates,&[style])[0][0];')
    s=once(s,'let net=nn9::price(&y.pos.s,kind,src,target,if kind=="draw"{y.law.due.max(1)}else{-1});','''let due=if kind=="draw"{y.law.due.max(1)}else{-1};
     let net=if w.share.on(draw::DIRECT){nn9::batch(&mut w.share,&y.pos.s,kind,src,target,due)}
     else{nn9::price(&y.pos.s,kind,src,target,due)};''')
    s=once(s,'let z=edge(&mut self.w,&pre,&o,Some(rank),fee)?;', 'let z=draw::event(&mut self.w,&pre,&o,rank,fee,lane)?;')
    v['e58.rs']=s
    return v
if __name__=='__main__':compile_bin(sys.argv[1],variant())
