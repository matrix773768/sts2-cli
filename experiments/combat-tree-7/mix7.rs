// Couple two independent proof paths to a single menu and a single tree.
// M never consults a future execution. The second request is optional,
// never takes evidence or a witness from the first table.
struct Mix7{tree:Run6,p:Params7,queries:usize,live:Option<Live7>,retired:bool}
impl Mix7{
    fn read(g:&Game,s:State,x:&mut Tokens)->Self{
        let tree=Run6::read(g,s,x);let p=Params7::read(x);
        assert!(tree.lim.mode==6 && p.pre==0 && p.post_ok==0);
        Self{tree,p,queries:0,live:None,retired:false}
    }
    fn act(&mut self,s:State,hp:u32,net:&Net,cfg:Config2,step:usize,log:u8)->Action7{
        let st=Instant::now();
        if let Some(v)=&mut self.live{
            if let Some(mut a)=v.act(&self.tree.core.base,s,hp,step,2){
                self.tree.core.turn+=a.m.turn as usize;a.ns=st.elapsed().as_nanos();return a
            }
            self.retired=true;self.live=None;self.tree.retired=true;
            println!("F7 {step} 2")
        }
        let turn=self.tree.core.turn;
        let r=self.tree.choose(s,hp,net,cfg,step,log.min(1));
        let (quote,orig)=self.tree.echo7;
        let g=&self.tree.core.base;
        let mut p=self.p;
        let mut work=r.work;
        let src=match r.src{1=>6,2=>7,0=>0,_=>unreachable!()};
        if src==0&&!self.retired&&!self.tree.retired && p.post>0&&self.queries<p.tries
            && gate7(s,p,false,turn)&&r.n>1 && (!r.m.state.won()||r.c>0)&&quote>0.00001{
            let extra=(quote-1000.*r.c as f64).max(0.);
            if p.gate&64!=0&&extra>3000.{p.post=0}
            if p.gate&128!=0{
                // Wide requests for narrow forecast residuals only.
                if extra>6500.{p.post=0}
                else if extra>2000.{p.post=(p.post/5).max(1)}
            }
            if p.post>0{
                self.queries+=1;
                let f=Front{m:r.m,path:r.path,len:r.len,spent:r.c as u32,turns:r.m.turn as u8,carry:()};
                let v=Visit7::run(g,s,p,net,cfg,Some(f),hp,step,log);
                work+=v.dp.m.nodes;
                v.record(step,turn,hp,self.queries);
                if v.src!=0{
                    let kind=v.src;let mut live=v.install();
                    let mut res=live.act(g,s,hp,step,kind).unwrap();
                    self.tree.core.turn=turn+res.m.turn as usize;self.live=Some(live);
                    res.nodes=work;res.ns=st.elapsed().as_nanos();res.idx=r.old;res.n=r.n;
                    return res
                }
            }
        }
        if log>0&&r.src!=2{println!("S7 {step} {} {orig}",scaled_t(quote))}
        Action7{m:r.m,path:r.path,len:r.len,c:r.c,src,n:r.n,idx:r.old,nodes:work,ns:st.elapsed().as_nanos()}
    }
}
fn mix7(g:&Game,initial:State,net:&Net,x:&mut Tokens){
    let cfg=Config2::read(x);let mut mix=Mix7::read(g,initial,x);let mut rng=stream(0,num(x),0);
    let log:u8=num(x);let single:u8=num(x);let mut s=if single>0{read_state(x)}else{initial};
    if single>0{mix.tree.core.turn=num(x)}
    let (mut fees,mut uses)=(0,0);let mut w=Work::default();
    for step in 0..128{
        if s.won()||telegraph(g,&s).0>170{break}
        let turn=mix.tree.core.turn;let z=mix.act(s,u32::MAX,net,cfg,step,log);
        if single>0{line7(step,turn,s,&z,0);break}
        fees+=z.c;
        uses+=z.path.to_le_bytes()[..z.len as usize].iter().map(|&a|u32::from(consumed7(a))).sum::<u32>();
        let y=draw(g,z.m,&mut w,&mut rng);
        line7(step,turn,s,&z,code10(y));s=y
    }
    println!("B {fees} {} {} {uses}",s.won()as u8,code10(s))
}
fn native_mix7(g:&Game,initial:State,net:&Net,x:&mut Tokens,st:&mut Option<Mix7>){
    let cfg=Config2::read(x);let step:usize=num(x);
    if step==0{*st=Some(Mix7::read(g,initial,x))}
    let mix=st.as_mut().unwrap();assert!(mix.tree.core.agrees(g,initial));
    let hp:u32=num(x);let s=read_state(x);
    let turn=mix.tree.core.turn;
    let a=mix.act(s,hp,net,cfg,step,0);
    line7(step,turn,s,&a,0)
}
