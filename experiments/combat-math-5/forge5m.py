"""Inject only the t=0 callback, test ports and atomic rescue into the pinned C1."""
from ctx5 import *
def generate():
    s=chain4.chain_src()
    assert s.encode()==(Z4/'build/chain/code.rs').read_bytes()
    def sub(a,b):
        nonlocal s
        assert s.count(a)==1,a;s=s.replace(a,b)
    sub('fn main(){',(H5/'price.rs').read_text()+'\nfn main(){')
    sub('if k==0 && local>=0.', 'if k==0 && local== -2. {} else if k==0 && local>=0.')
    sub('if (8..=10).contains(&self.model){','''if self.model>=12{
                if let Some(&v)=self.correct.get(&(g,b)){self.count[6]+=1;return Ok(v)}
                let v=self.window5(g,b)?;
                self.correct.insert((g,b),v);self.count[3]+=1;
                if self.trace{self.events.push((g,b,v))}
                return Ok(v)
            }
            if (8..=10).contains(&self.model){''')
    sub('if self.trace{self.events.push((g,b,v))}\n        }','if self.trace && self.model<8{self.events.push((g,b,v))}\n        }')
    sub('if kind==10{','if kind==10||kind>=12{')
    sub('let (v,p)=if kind==2{','''if kind>=20{
            let q=match kind{
                20|21=>z.known(g,h,b,e,d).unwrap(),
                22=>z.leaf(g,b,-1.),23=>z.leaf(g,b,-2.),
                24=>z.window5(g,b).unwrap(),
                _=>unreachable!()
            };
            println!("{q}");io::stdout().flush().unwrap();continue
        }
        let (v,p)=if kind==2{''')
    sub('fallback=if reason==0{0}else{1};','''fallback=if reason==0{0}else{1};
                        let redo=if kind>=12 && reason!=0{
                            let mut c=Search{program:Program::lower(deck(z.a)),a:z.a,model:10,hp:z.hp,left:2_000_000,..Search::default()};
                            let ans=c.pick(2,g,h,b,e,d);z.visits+=c.visits;z.edges+=c.edges;
                            ans.ok()
                        }else{None};
                        if let Some(r)=redo{r}else{
                        if kind>=12 && reason!=0{fallback=2;}''')
    sub('shallow=base.pick(2,g,h,b,e,d).unwrap();shallow','shallow=base.pick(2,g,h,b,e,d).unwrap();shallow}')
    return s
if __name__=='__main__':gen5('joint',generate())
