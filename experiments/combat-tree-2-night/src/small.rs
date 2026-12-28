// The table stores only offsets. Equal cost tests still inspect every
// state byte. The sequence of new records matches the original DFS.
#[derive(Default)]
struct Seen2 {slots:Vec<usize>,data:Vec<(State,u32)>}
impl Seen2{
    fn len(&self)->usize{self.data.len()}
    fn clear(&mut self){
        self.data.clear();
        self.slots.fill(0)
    }
    fn duplicate(&mut self,s:&State,paid:u32)->bool{
        if self.data.len()*8>=self.slots.len()*5{
            self.slots=vec![0;(self.slots.len()*2).max(64)];
            let mask=self.slots.len()-1;
            for (i,(y,_))in self.data.iter().enumerate(){
                let mut k=filter_hash(y)as usize&mask;
                while self.slots[k]!=0{k=(k+1)&mask}
                self.slots[k]=i+1
            }
        }
        let mask=self.slots.len()-1;
        let mut k=filter_hash(s)as usize&mask;
        while self.slots[k]!=0{
            let y=&mut self.data[self.slots[k]-1];
            if &y.0==s{
                if y.1<=paid{return true}
                y.1=paid;return false
            }
            k=(k+1)&mask
        }
        self.data.push((*s,paid));
        self.slots[k]=self.data.len();
        false
    }
}
fn offer_slot(tab:&mut[usize],v:&Offer,pool:&[Offer])->Option<usize>{
    let mask=tab.len()-1;
    let m=&v.f.m;
    let mut j=(filter_hash(&m.state)as usize^m.after^((m.draw as usize)<<6))&mask;
    while tab[j]!=0{
        let i=tab[j]-1;
        if &pool[i].f.m==m{return Some(i)}
        j=(j+1)&mask;
    }
    tab[j]=pool.len()+1;
    None
}
