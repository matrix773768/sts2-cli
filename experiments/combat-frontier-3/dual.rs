use allocation::{Bid as Payment,Supply as Conditional};
#[derive(Clone,Copy)]
struct PublicTurn { hand:Hand, depth:u8, active:bool, deal:bool }
fn unpack(b:&Payment<Point>)->Choice{Choice{y:b.act,paid:b.paid as u8,quote:b.total}}
impl Conditional for PairActor {
    type State=PublicTurn;
    type Act=Point;
    type Menu=Points;
    fn menu(&mut self,z:&PublicTurn)->Points{
        self.calls+=1;
        self.menus.options(z.hand,z.active||self.detail-z.depth<self.draws)
    }
    fn permitted(&self,z:&PublicTurn,y:Point)->bool{y.available(z.hand.g.hp)}
    fn prefer(&self,z:&PublicTurn,x:&Payment<Point>,y:&Payment<Point>)->bool{
        better(&unpack(x),&unpack(y),z.hand)
    }
    fn stop(&self,z:&PublicTurn,b:&Payment<Point>)->bool{b.act.left(z.hand.g.hp)==[0,0]}
    fn continuation(&mut self,z:&PublicTurn)->Option<f64>{
        if z.deal{return Some(self.pre(z.hand.g,z.depth))}
        if z.active{self.decisions.get(&z.hand).map(|v|v.quote)}else{None}
    }
    fn remember(&mut self,z:&PublicTurn,b:&Payment<Point>){
        if z.active { self.decisions.insert(z.hand,unpack(b)); }
    }
    fn observations(&mut self,z:&PublicTurn,y:Point,mut offer:impl FnMut(&mut Self,f64,f64,Option<&PublicTurn>)){
        self.quotes+=1;
        let s=z.hand;
        let hp=y.left(s.g.hp);
        if hp==[0,0]{offer(self,1.,0.,None);return}
        if y.extra>0{
            extra_duo(self.rules.a,s,y,|hand,p|offer(self,p,0.,Some(&PublicTurn{hand,..*z})));
            return
        }
        let paid=pays(hp,enemy(self.i,s.g.z).hit,s.d+y.guard,false);
        let mut g=y.next(s);
        // Only the forecast changes. Physical execution is in consume().
        if z.active {
            let k=self.arm.as_bytes()[0];
            if matches!(k,b'U'|b'X'){g.b=rest(self.rules.a,g.f,EMPTY)}
            if matches!(k,b'V'|b'X'){
                for j in 0..2{g.v[j]=g.v[j].min(s.g.v[j].saturating_sub(1))}
            }
        }
        let depth=z.depth-u8::from(!z.active);
        // The next normal hand uses the same allocator after a conditional deal.
        offer(self,1.,paid,Some(&PublicTurn{hand:Hand{g,..Hand::default()},depth,active:false,deal:true}));
    }
}
