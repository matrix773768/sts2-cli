// At distant turns the price is a function of two remaining demands.
// Both are paid for from a single hand. All effects are integrated after
// minimizing each public hand, including partial cancellations of this hit.
const SIDE:usize=50;
const AREA:usize=SIDE*SIDE;
type Surface=Rc<Vec<f64>>;
fn coord(h:[u8;2])->usize{h[0]as usize*SIDE+h[1]as usize}
#[derive(Default)]
struct Warehouse{
    index: Map<(u8,[u8;2],u8),Surface>,
    tail:Surface,
    count:u64,
}
fn layer(out:&mut [f64],y:Point,prices:&[f64],due:[u8;2],flat:bool){
    let [x0,x1]=y.x.map(|x|(x as usize).min(SIDE-1));
    let [u0,u1]=y.need.map(|x|x as usize);
    if u0>=SIDE||u1>=SIDE{return}
    let u=pays([1,0],due,y.guard,flat);
    let v=pays([0,1],due,y.guard,flat);
    let both=pays([1,1],due,y.guard,flat);
    for row in u0..SIDE {
        let z=row.saturating_sub(x0)*SIDE;
        let live=row>x0;
        let col=&mut out[row*SIDE..(row+1)*SIDE];
        let first=prices[z]+if live{u}else{0.};
        let due=if live{both}else{v};
        for q in &mut col[u1..x1+1]{*q=q.min(first)}
        let start=x1+1;
        let end=z+SIDE-x1;
        for (p,a) in col[start..].iter_mut().zip(&prices[z+1..end]){
            *p=p.min(*a+due)
        }
    }
}
impl PairActor{
    fn far(&mut self,z:u8,v:[u8;2],f:u8)->Surface{
        if z>=self.end{return self.far.tail.clone()}
        let v=v.map(|k|k.min(1));
        let key=(z,v,f);
        if let Some(val)=self.far.index.get(&key){return val.clone()}
        let due=enemy(self.i,z);
        let mut out=vec![0.;AREA];
        let mut tmp=vec![0.;AREA];
        let mut next:Map<([u8;2],u8),Surface>=Map::default();
        for &(h,_,w)in self.rules.deal(f,rest(self.rules.a,f,EMPTY)).iter(){
            tmp.fill(1e9);
            let s=Hand{g:Fight{z,f,v,..Fight::default()},q:due.shield,h,e:3,d:0};
            for &opt in self.menus.options(s,false).iter(){
                let v=opt.v.map(|k|k.saturating_sub(1).min(1));
                let k=(v,opt.f);
                let prices=next.entry(k).or_insert_with(||self.far(z+1,v,opt.f));
                layer(&mut tmp,opt,prices,due.hit,self.flat);
                self.far.count+=1;
            }
            for (t,&x)in out.iter_mut().zip(&tmp){*t+=w*x}
        }
        assert_eq!(out[0],0.);
        let val=Rc::new(out);
        self.far.index.insert(key,val.clone());val
    }
}
