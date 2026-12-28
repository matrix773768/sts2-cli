from build5 import *
def integrate(src,d):
    save(d/'online5.rs',(HOME/'online5.rs').read_bytes())
    src=once(src,'mod facts5;','mod facts5;mod online5;')
    src=once(src,'t.leaf<=4','t.leaf<=30')
    src=once(src,'fn bill(&mut self,f:Front)->f64{','''fn bill(&mut self,f:Front)->f64{
        if self.cfg.leaf>=5 && !f.m.state.won(){
            let at=Instant::now();
            let v=price5(self.data.p.game,f,self.cfg.leaf);
            self.data.stats.net_calls+=1;self.data.stats.net_ns+=at.elapsed().as_nanos();
            return v;
        }''')
    src=once(src,'if self.cfg.flags&1==0{return}', '''if self.cfg.flags&128!=0 && (what==1||what==2||what==5) && (i!=0||what==2){
            let root=if i==0{j}else{self.nodes[i].root};
            EX5.with(|v|{let mut b=v.borrow_mut();if root>=b.len(){b.resize(root+1,(0,0,0));}let slot=&mut b[root];
                if slot.0==0{slot.0=self.z.commits+1;slot.1=self.z.fuel}slot.2+=1;
            });
        }
        if self.cfg.flags&1==0{return}''')
    src=once(src,'self.nodes[0].acts.push(Move2::new(Rate{f,b}));','''self.nodes[0].acts.push(Move2::new(Rate{f,b}));
            if self.cfg.flags&128!=0{EX5.with(|v|v.borrow_mut().push((0,0,0)))}''')
    src=once(src,'pub(super) fn execute(){',(HOME/'tree5.rs').read_text('utf8')+'\npub(super) fn execute(){\n    boot5();')
    return once(src,'"teach5"=>','"fight5"|"compare5"=>fight5(&g,initial,&net,cmd,&mut x),\n            "teach5"=>')
