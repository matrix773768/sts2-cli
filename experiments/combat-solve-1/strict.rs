// Lower bound on the marginal value of reducing one living enemy's HP.
// Measured in whole HP rounded down only after summing; no FP decision.
fn reach(h:B,e:u8,v:bool,art:bool)->u8{
    let a=if v{9}else{6};
    let direct=h[0].min(e)*a;
    if e<2||h[2]==0{return direct}
    direct.max((if v{12}else{8})+h[0].min(e-2)*if art&&!v{6}else{9})
}
fn kill(h:B,life:u8,v:bool,art:bool)->u8{
    if reach(h,3,v,art)>=life{0}
    else if h[8]>0&&reach(h,5,v,art)>=life{3}else{250}
}
fn lower(list:&Hands,low:u8,high:u8,hit:u8,v:bool,art:bool)->u64{
    let mut num=0;
    for &(h,_,w)in &list.1{
        // The other hands get monotonicity only. In particular no
        // hindsight-based choice is made before the reveal.
        if h[7]>0{continue}
        let lo=kill(h,low,v,art);if lo==250{continue}
        let mut guard=hit.saturating_sub(5*h[1].min(3));
        if h[8]!=0{guard=guard.min(3+hit.saturating_sub(5*h[1].min(5)))}
        num+=w*guard.min(kill(h,high,v,art)).saturating_sub(lo)as u64
    }
    num
}
impl Engine{
    fn safe(&mut self,t:u8,g:G,b:B,m:&[Move],mut bits:u32)->u32{
        if m.len()<2||!g.h.contains(&0)||t<=1{return bits}
        let j=usize::from(g.h[0]==0);
        let mut applicable=false;let old=bits;
        for (i,a)in m.iter().enumerate(){
            if a.hp()==0||bits&(1<<i)==0{continue}
            for z in &m[i+1..]{
                if z.hp()==0||a.c>=z.c||a.hp()<=z.hp()||a.g.v!=z.g.v||a.g.w!=z.g.w{continue}
                // All other fields must agree across both nonterminal ends.
                if !applicable{self.cnt.eligible+=1;applicable=true}
                if self.mode!=1{break}
                let (d,n)=enemy_hit(a.g.i,a.g.m,a.g.s,j);let hit=d*n;
                let extra=z.c-a.c;
                let low=z.g.h[j]+z.g.q[j];let high=a.g.h[j]+a.g.q[j];
                let v=a.g.v[j]!=0;let art=a.g.w!=0;
                if hit<=extra||low>45{continue}
                self.cnt.tests+=1;
                let tic=if self.profile{Some(Instant::now())}else{None};
                let key=bag(b)as u64|((low as u64)<<9)|((high as u64)<<17)|
                    ((hit as u64)<<25)|((v as u64)<<33)|((art as u64)<<34);
                let ceil=if let Some(&x)=self.proof.get(&key){self.cnt.bound_hits+=1;x}else{
                    let list=self.deals(b,true);
                    let num=lower(&list,low,high,hit,v,art);
                    let k=((num+list.0-1)/list.0)as u8;
                    self.proof.insert(key,k);k
                };
                if let Some(start)=tic{self.cnt.rule_ns+=start.elapsed().as_nanos()as u64}
                if ceil>extra{
                    bits&=!(1<<i);self.cnt.cuts+=1;
                    if self.audit.len()<12{
                        let x=a.g;let mut row=vec![t as u64,a.p as u64,z.p as u64,a.c as u64,z.c as u64,z.hp()as u64];
                        row.extend([x.i,x.h[0],x.h[1],x.v[0],x.v[1],x.m,x.s,x.w,x.q[0],x.q[1],x.f].iter().chain(&b).map(|&v|v as u64));
                        self.audit.push(row)
                    }
                    break
                }
            }
            if applicable&&self.mode!=1{break}
        }
        if old!=bits{self.cnt.affected+=1}
        bits
    }
}
