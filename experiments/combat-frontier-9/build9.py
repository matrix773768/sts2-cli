"""Generate an isolated kernel from the frozen F8 units. Every splice is checked."""
from f9 import *
def edit(t,a,b):
    assert t.count(a)==1,a
    return t.replace(a,b)
def build(tag):
    verify('BASE');guard()
    spec=get(U/'bin/proto.json')
    for k,v in spec['src'].items():assert digest(X/k)==v
    body=(X/'core.rs').read_text()
    for k in ('stock','allocation','joint','feed'):
        body=edit(body,'include!("'+k+'.rs");',(X/(k+'.rs')).read_text())
    body+= (E/'draw9.rs').read_text()
    for a,b in [
      ('struct Engine {','''struct Engine {
        plan:[u16;4], canonical:Vec<usize>,complete:u64,reduced:u64,hits:u64,distinct:u64,
        sleep_hp:u16, wake:Vec<(u16,u16)>,'''),
      ('struct Body {hp:', 'struct Body {wake:u8,hp:'),
      ('let body=Body{hp:', 'let body=Body{wake:0,hp:'),
      ('g:Body{hp:left','g:Body{wake:g.wake,hp:left'),
      ('if samples==0||count<=samples as u64{','''if samples>=100{
                self.approx(&mut v,z,h,pool,left,samples-100);
            }else if samples==0||count<=samples as u64{'''),
      ('self.hands.get(&key){return','self.hands.get(&key){self.hits+=1;return'),
      ('let d=Rc::new(v);','self.distinct+=v.len()as u64;let d=Rc::new(v);'),
      ('r.stock,5,self.samples','r.stock,5,self.proposal((self.detail-depth).min(2)as usize)'),
      ('if self.samples==0{0}else{self.samples.min(2)}','if self.plan[3]!=0{self.plan[3]}else if self.samples==0{0}else{self.samples.min(2)}'),
      ('let mut fields=line.split_ascii_whitespace();','''let (data,controls)=line.split_once('|').unwrap_or((line,""));
    let mut fields=data.split_ascii_whitespace();'''),
      ('engine.prepare();','''engine.prepare();
    if !controls.is_empty(){
        let mut f=controls.split_ascii_whitespace().map(|x|x.parse::<u16>().unwrap());
        engine.plan=std::array::from_fn(|_|f.next().unwrap());
        engine.sleep_hp=f.next().unwrap();
        if engine.sleep_hp>0{while let Some(a)=f.next(){engine.wake.push((a,f.next().unwrap()))}}
        assert!(f.next().is_none());
        let mut ids:Vec<_>=(0..ncard).collect();
        ids.sort_by_key(|&i|{let c=engine.cards[i];
             ((c.cost,c.hit,c.block,c.count,c.expose,c.power,c.burn),(c.draw,c.pin,c.area,c.conditional,c.bill,c.temporary,n(engine.vanish,i)))});
        engine.canonical=vec![0;ncard];
        for (k,&j)in ids.iter().enumerate(){engine.canonical[j]=k}
    }'''),
      ('let q=self.schedule[g.z as usize].1;','''let mut q=self.schedule[g.z as usize].1;
        if g.wake>0{q[0]=self.wake[(g.z-g.wake)as usize].1}'''),
      ('let due=self.due(g.z,depth,live);','''let mut due=self.due(g.z,depth,live);
        if g.wake>0{due[0]=self.wake[(g.z-g.wake)as usize].0 as f64}'''),
      ('let threat=(0..2)', '''let eel=self.sleep_hp>5000;
                    let change=g.wake==0 && if eel {left[0]<=self.sleep_hp-5000} else {
                        left[0]<self.sleep_hp && self.schedule.iter().take(g.z as usize+1).all(|v| v.0[0]==0)};
                    let threat=if change && eel {0.}else{(0..2)'''),
      ('sum::<f64>();','sum::<f64>()};'),
      ('q.value+=self.pre(m.after(s),','''let mut child=m.after(s);
                    if change {child.g.wake=g.z+1;}
                    q.value+=self.pre(child,'''),
      ('if kept.iter().any(|y|y.covers(&m)){continue}', 'if self.sleep_hp==0 && kept.iter().any(|y|y.covers(&m)){continue}'),
      ('kept.retain(|y|!m.covers(y));','if self.sleep_hp==0{kept.retain(|y|!m.covers(y));}'),
      ('engine.memo.len())','engine.memo.len(),engine.distinct,engine.hands.len(),engine.hits,engine.complete,engine.reduced)'),
      ('"V {due:.12} {} {} {} {}"','"V {due:.12} {} {} {} {} {} {} {} {} {}"'),
      ('"act"=>{','''"visible"=>{
            let mut s=engine.open(body,next!(),stock);
            s.e=next!();s.d=next!();s.shield=[next!(),next!()];
            let q=engine.pick(s,engine.detail,true);
            println!("V {:.12} {} {} {} {} {} {} {} {} {}",q.value,engine.aborted,engine.visits,engine.trials,engine.memo.len(),engine.distinct,engine.hands.len(),engine.hits,engine.complete,engine.reduced)
        },
        "act"=>{''')]:
        body=edit(body,a,b)
    src=W/'src'/(tag+'.rs');put(src,body.encode())
    exe=W/'bin'/(tag+'.exe');exe.parent.mkdir(parents=True,exist_ok=True);assert not exe.exists()
    args=spec['flags'][:-3]+[str(src),'-o',str(exe)]
    start=tick(tag,True)
    v=subprocess.run(args,cwd=E,env=dict(os.environ,PATH=str(BIN)+os.pathsep+os.environ['PATH']),capture_output=True)
    log(exe.with_suffix('.json'),dict(args=args,time=time.monotonic()-start['clock'],output=v.stderr.decode(errors='replace'),
        src=digest(src),sha=digest(exe)if exe.exists()else None))
    if v.returncode:print(v.stderr.decode(errors='replace'));v.check_returncode()
    print(exe.name,digest(exe))
if __name__=='__main__':build(sys.argv[1])
