// Append to the independent physical reader. At the outer backup use a rational
// potential on a finite set, and the ten-turn unpruned lower value everywhere else.
fn product_u(a:U,b:U)->U{
    let mut out=ZERO;
    for i in 0..N{
        if b.0[i]==0{continue}
        let y=a.mul(b.0[i]);let mut z=ZERO;
        for j in 0..N{if i+j<N{z.0[i+j]=y.0[j]}else{assert_eq!(y.0[j],0)}}
        out.plus(z,1);
    }
    out
}
fn wide(x:&[u64])->U{let mut v=ZERO;v.0.copy_from_slice(x);v}
fn main(){
    let mut z=Reader::new(22,11);let mut todo=vec![];
    for (i,line)in io::stdin().lock().lines().enumerate(){
        let x:Vec<u64>=line.unwrap().split_whitespace().map(|s|s.parse().unwrap()).collect();
        if i==0{
            z.mult=wide(&x);
            for u in &mut z.base[10]{*u=product_u(*u,z.mult)}
            z.unit[11]=product_u(z.unit[11],z.mult);continue
        }
        let b:B=x[11..21].iter().map(|k|u8::try_from(*k).unwrap()).collect::<Vec<_>>().try_into().unwrap();
        let y:Vec<u8>=x[..11].iter().map(|k|u8::try_from(*k).unwrap()).collect();
        let g=G{i:y[0],h:[y[1],y[2]],v:[y[3],y[4]],m:y[5],s:y[6],w:y[7],q:[y[8],y[9]],f:y[10]};
        let value=wide(&x[21..]);
        assert!(z.corr.insert((g,b),product_u(value,z.unit[10])).is_none());
        todo.push((g,b,value))
    }
    for (i,(g,b,v))in todo.iter().enumerate(){
        let l=z.before(*g,*b,11);let expected=product_u(*v,z.unit[10]).mul(4*H*2520u64.pow(3));
        assert!(l>=expected,"{i} {} {}",l.text(),expected.text());
        if i%500==0{eprintln!("checked {i} states {} edges {}",z.cache.len(),z.edges)}
    }
    println!("{} {} {} {} {} {}",todo.len(),z.cache.len(),z.edges,z.drawn,z.hit,z.visits)
}
