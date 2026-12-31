// Never interpolate across the discontinuity between dead and living units.
// A positive residual at a grid point remains positive in the next layer.
const STRIDE:usize=3;
const SIDE:usize=49usize.div_ceil(STRIDE)+1;
const AREA:usize=SIDE*SIDE;
type Surface=Rc<Vec<f64>>;
fn projection(v:&[f64],h:[u8;2])->f64{
    fn span(x:u8)->(usize,usize,f64){
        if x==0{return (0,0,0.)}
        let a=(x as usize).max(STRIDE);
        let lo=a/STRIDE;
        (lo,(lo+1).min(SIDE-1),(a%STRIDE)as f64/STRIDE as f64)
    }
    let (a,b,u)=span(h[0]);let (c,d,w)=span(h[1]);
    let line=|k:usize|v[k*SIDE+c]*(1.-w)+v[k*SIDE+d]*w;
    line(a)*(1.-u)+line(b)*u
}
fn layer(out:&mut [f64],y:Point,prices:&[f64],due:[u8;2],flat:bool){
    let [u0,u1]=y.need.map(|x|(x as usize).div_ceil(STRIDE));
    if u0>=SIDE||u1>=SIDE{return}
    let [lim0,lim1]=y.x.map(|x|(x as usize/STRIDE).min(SIDE-1));
    let [x0,x1]=y.x.map(|x|((x as usize+(STRIDE-1)/2)/STRIDE).min(SIDE-1));
    let u=pays([1,0],due,y.guard,flat);
    let v=pays([0,1],due,y.guard,flat);
    let both=pays([1,1],due,y.guard,flat);
    for row in u0..SIDE {
        let alive=row>lim0;
        let base=if alive{row.saturating_sub(x0).max(1)*SIDE}else{0};
        let col=&mut out[row*SIDE..(row+1)*SIDE];
        let only=prices[base]+if alive{u}else{0.};
        let payment=if alive{both}else{v};
        for q in &mut col[u1..lim1+1]{*q=q.min(only)}
        if x1>lim1{col[x1]=col[x1].min(payment+prices[base+1])}
        for (q,p)in col[x1+1..].iter_mut().zip(&prices[base+1..base+SIDE-x1]){
            *q=q.min(*p+payment)
        }
    }
}
