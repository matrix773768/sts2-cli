// Built only for differential tests; never linked into timed search.
thread_local! { static COUNTS:std::cell::RefCell<[u64;11]>=std::cell::RefCell::new([0;11]); }
fn bump(i:usize) {COUNTS.with(|v|v.borrow_mut()[i]+=1)}
fn bench<F,T>(n:u32,mut f:F)->u128 where F: FnMut()->T {
    let t=Instant::now();for _ in 0..n {std::hint::black_box(f());}t.elapsed().as_nanos()
}
fn dump(g:G)->[u8;11]{[g.i,g.h[0],g.h[1],g.v[0],g.v[1],g.m,g.s,g.w,g.q[0],g.q[1],g.f]}
fn main(){
    use std::hint::black_box as bb;
    for line in io::stdin().lock().lines(){
        let x:Vec<u8>=line.unwrap().split_whitespace().map(|s|s.parse().unwrap()).collect();
        let (a,e,d)=(x[0],x[32],x[33]);
        let g=G{i:x[1],h:[x[2],x[3]],v:[x[4],x[5]],m:x[6],s:x[7],w:x[8],q:[x[9],x[10]],f:x[11]};
        let (h,b):(B,B)=(x[12..22].try_into().unwrap(),x[22..32].try_into().unwrap());
        let mut q=Search{a,program:Program::lower(deck(a)),..Search::default()};
        COUNTS.with(|v|*v.borrow_mut()=[0;11]);
        let mut r=Vec::new();q.program.emit(g,e,d,0,Z,&mut r);
        let calls=COUNTS.with(|v|*v.borrow());
        let n=r.len();
        let (den,draw)=hands(a,g.f,b);
        print!("[{:?},{n},[",calls);
        let mut sep="";
        for o in r{
            assert_eq!(fits(h,o.need),(0..10).all(|k|h[k]>=o.need[k]));
            if !fits(h,o.need){continue}
            print!("{sep}[{},{:?},{},{:?},{},{},{}]",o.word,dump(o.g),o.c,o.need,o.reveal,o.e,o.d);
            sep=",";
        }
        print!("],{den},[");
        for (j,(take,left,w)) in draw.iter().enumerate(){
            if j>0{print!(",")}
            print!("[{take:?},{left:?},{w}]")
        }
        let _=q.menu(g,e,d);
        let mut tmp=Vec::with_capacity(n);
        let full=(g,h,b,e,d);
        let mut ns=vec![];
        if x[34]!=0 {
            ns.push(bench(50000,||bb(full)));
            ns.push(bench(50000,||advance(bb(g),bb(d))));
            ns.push(bench(10000,||Program::lower(bb(deck(a)))));
            ns.push(bench(1000,||{tmp.clear();q.program.emit(g,e,d,0,Z,&mut tmp);bb(tmp.len())}));
            ns.push(bench(500,||hands(a,g.f,bb(b))));
            ns.push(bench(50000,||q.menu(bb(g),e,d)));
            ns.push(bench(50000,||{let v=bb(q.program.slots[0]);absorb(g.h[0],g.q[0],strike_points(v.op.base.into(),100,g.v[0]>0))}));
        }
        println!("],{:?},[{}, {}, {}, {}]]",ns,std::mem::size_of_val(&full),std::mem::size_of::<Out>(),std::mem::size_of::<Program>(),std::mem::size_of::<G>());
        io::stdout().flush().unwrap();
    }
}
