from ctx4 import *
def generate(tag):
    src=build3.streamlined()
    assert src.encode()==(Z3/'build/x2/code.rs').read_bytes()
    def one(a,b):
        nonlocal src
        assert src.count(a)==1,a
        src=src.replace(a,b)
    one('struct Search{program:Program,','''struct Search{program:Program,
        count:[u64;10], trace:bool, events:Vec<(G,B,f64)>,''')
    one('fn main(){',(H4/'window.rs').read_text()+'\nfn main(){')
    one('let (val,_)=self.pick(t,g,h,r,3,0)?;', '''let val=if t==1 && self.model==5 {self.all(g,h,r,3,0)?}
            else if t==1 && self.model==6 {self.tactical(g,h,r,3,0)?}
            else{self.pick(t,g,h,r,3,0)?.0};''')
    one('self.pre.insert((t,g,b),v);Ok(v)','''if t==1 && self.model>=5{
            self.count[3]+=1;
            if self.trace{self.events.push((g,b,v))}
        }
        self.pre.insert((t,g,b),v);Ok(v)''')
    one('let v=self.leaf(g,b);','self.count[4]+=1;let v=self.leaf(g,b);')
    one('if self.visits>self.left','if self.visits+self.count[0]>self.left')
    one('let mut z=Search::default();','let mut z=Search::default();let mut base=Search::default();')
    one('if data=="clear"{z=Search::default();','if data=="clear"{base=Search::default();z=Search::default();')
    one('if x[0]!=0{z=', 'if x[0]!=0{base=Search::default();z=')
    one('let (v,p)=z.pick(t,g,x[24..34].try_into().unwrap(),x[14..24].try_into().unwrap(),x[34],x[35]).unwrap_or((-1.,0));','''
        assert!(matches!(g.i,0|7)&&matches!(z.a,4|12)&&g.f==0);
        let h:B=x[24..34].try_into().unwrap();let b:B=x[14..24].try_into().unwrap();
        let (e,d)=(x[34],x[35]);let kind=x[36];
        z.count=[0;10];z.events.clear();z.trace=x[0]==2;
        let mut fallback=0;let mut gate_ns=0;let mut reason=0;let mut hits=[0;2];
        let mut shallow=(0.,0);let mut pre_ns=0;
        let (v,p)=if kind==2{
            z.pick(t,g,h,b,e,d).unwrap_or((-1.,0))
        }else if kind==7{
            (z.all(g,h,b,e,d).unwrap(),0)
        }else{
            assert_eq!(t,2);
            if x[0]!=0{base=Search{program:Program::lower(deck(z.a)),a:z.a,model:2,..Search::default()}}
            base.visits=0;base.hits=0;base.edges=0;base.hp=z.hp;base.left=2_000_000;
            base.count=[0;10];
            shallow=base.pick(2,g,h,b,e,d).unwrap();
            pre_ns=st.elapsed().as_nanos();
            let start=Instant::now();(hits,reason)=forecast(g,h,e,z.a);gate_ns=start.elapsed().as_nanos();
            if reason==0{shallow}else{
                z.pick(3,g,h,b,e,d).unwrap_or_else(|_|{fallback=1;shallow})
            }
        };
        let mut nodes=z.visits+z.count[0];let mut edges=z.edges+z.count[1];let mut warm=z.hits;
        if kind>=5&&kind!=7{
            nodes+=base.visits;edges+=base.edges;warm+=base.hits;
        }''')
    one('println!("{} {} {} {} {} {} {} {}",p,v,z.visits,z.edges,z.hits,z.pre.len(),z.opts.len(),st.elapsed().as_nanos());','''let ns=st.elapsed().as_nanos();
        print!("{p} {v} {nodes} {edges} {warm} {} {} {ns} {reason} {} {} {gate_ns} {pre_ns} {fallback} {} {}",z.pre.len()+base.pre.len(),z.opts.len()+base.opts.len(),hits[0],hits[1],shallow.1,shallow.0);
        for a in z.count{print!(" {a}")}
        for (g,b,v) in &z.events{
            print!(" |");
            for n in [g.i,g.h[0],g.h[1],g.v[0],g.v[1],g.m,g.s,g.w,g.q[0],g.q[1],g.f].iter().chain(b){print!(" {}",n)}
            print!(" {v}")
        }
        println!();''')
    if tag!='one':
        from local4 import revise
        src=revise(src,tag)
    return src
if __name__=='__main__':gen4(sys.argv[1],generate(sys.argv[1]))
