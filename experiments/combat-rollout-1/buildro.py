"""Checked source transforms. Original same/rank0 remain directly callable."""
from envro import *
import compile2
build=bind(compile2.build)
once=compile2.once
def source():
    folder=ss.OUT/'bin/release1'
    files={}
    for k,h in read(folder/'pin.json')['generated'].items():
        assert digest(folder/k)==h
        files[k]=(folder/k).read_text('utf8')
    return files
def setup(v):
    nn=v['nn9.rs']
    nn=once(nn,'pub fn init(){NET.get_or_init(||online5::Reader5::open(&std::env::var("TREE9_MODEL").unwrap()));}', '''
static COUNT:std::sync::atomic::AtomicUsize=std::sync::atomic::AtomicUsize::new(0);
pub fn loaded()->usize{COUNT.load(std::sync::atomic::Ordering::Relaxed)}
pub fn init(){NET.get_or_init(||{
    assert_eq!(COUNT.fetch_add(1,std::sync::atomic::Ordering::Relaxed),0);
    online5::Reader5::open(&std::env::var("TREE9_MODEL").unwrap())
});}''')
    v['nn9.rs']=nn
    w=v['wide12.rs']
    w=once(w,'pub struct Store{','pub struct Store{\n pub ro:Roll,')
    w=once(w,'Store{mid_ss:', 'Store{ro:Roll::default(),mid_ss:')
    w=once(w,'let mut seen=HashSet::new();\n    for (j,style)', '''let mut seen=HashSet::new();
    let mut ends=Vec::new();
    for (j,style)''')
    w=once(w,'let base=if end{absolute(&y.pos)}else{','''if self.ro.small{
                    let artificial=path.len()==11 && !end&&!choice&&y.stop.is_none()
                        && !matches!(op.run,Action::EndTurn|Action::CombatResolveChoice{..}|Action::CombatResolveChoiceTakeFirst{..});
                    self.ro.caps+=artificial as u64;
                    // An unresolved endpoint also needs its original public pre-edge state
                    // and triggering binding. Conservative equality, no approximate keys.
                    let before=if y.stop.is_some(){Some((cur.s.clone(),op.index))}else{None};
                    let endpoint=(y.pos.s.clone(),y.pos.spent,y.pos.borrowed,before,kind,y.law.due);
                    if ends.contains(&endpoint){self.ro.duplicates+=1;break}
                    ends.push(endpoint);
                }
                let base=if end{absolute(&y.pos)}else if self.ro.skip{0.}else{''')
    w=once(w,'self.w.net_ns+=ns(clock);self.w.network+=1;', '''if self.w.inspect{
                       let other=nn9::price(&y.pos.s,kind,src,target,if kind=="draw"{y.law.due.max(1)}else{-1});
                       assert_eq!(net,other);assert_eq!(nn9::loaded(),1);
                    }
                    self.w.net_ns+=ns(clock);self.w.network+=1;''')
    w=once(w,' pub fn sample(&mut self,j:usize,ticket:u64)->Option<u8>{',''' pub fn sample(&mut self,j:usize,ticket:u64)->Option<u8>{
    if self.ro.variant>0{
        let mut z=Totals::default();
        let r=play(self,Some(j),ticket,self.ro.variant,&mut z,false,None).expect("rollout");
        self.steps+=r.steps;self.ro.summary.add(&z);
        return r.hp
    }''')
    w+='\n'+(HOME/'rollout.rs').read_text('utf8')
    if (HOME/'search.rs').exists():w+='\n'+(HOME/'search.rs').read_text('utf8')
    else:w+='\nfn intervene(_: &mut Rule,_:Spot,_:usize,_:&mut Vec<usize>,_:&mut Totals,_:bool)->Res<()>{unreachable!()}'
    v['wide12.rs']=w
    x=v['math12.rs']
    x=once(x,'    q.solve12(index);\n    let r=&q.nodes[0];','''    q.pool12.as_mut().unwrap().ro.variant=opt_d("RO1_RISK",0);
    q.solve12(index);
    let r=&q.nodes[0];''')
    x=once(x,'let stats=crate::json!({"ss":q.note_ss,','let stats=crate::json!({"ro":pool.ro.summary.dump(),"ss":q.note_ss,')
    v['math12.rs']=x
    t=v['tree9.rs']
    t=once(t,' let b=f.view();let info=json!', ''' if q["test_ro"].is_array(){return wide12::panel(q,kernel9::project(&d,&f,q["audit_salt"].as_u64())?)}
 let b=f.view();let info=json!''')
    if (HOME/'search.rs').exists():
        t=once(t,' for step_id in 0..400{',' let mut hist_ro=Vec::new();\n for step_id in 0..400{')
        t=once(t,'   let (seq,s)=math12::solver::quote12(','''   let mode=math12::solver::opt_d("RO1_MODE",0);
   let (seq,s)=if mode==6{
       let j=por12::list(&board(&pos.s),&kernel9::menu(&pos.s),&hist_ro)[0];
       (vec![j],json!({"menu":[[[j],0,0,0,0,false,0]],"j":0,"detail":{"kind":6}}))
   }else if mode>0{
       let ix=q["step_d"].as_u64().unwrap_or(0)+rows.iter().filter(|v:&&V|!v["s"].is_null()).count()as u64;
       wide12::search(pos.clone(),ix,mode,q["inspect"]==true)?
   }else{math12::solver::quote12(''')
        t=once(t,'count()as u64,depth,fuel)?;','count()as u64,depth,fuel)?};')
        t=once(t,'  if q["once"]==true{return Ok(json!','''  if s["detail"]["kind"]==6{if matches!(op,Action::EndTurn){hist_ro.clear()}else{hist_ro.push(j)}}
  if q["once"]==true{return Ok(json!''')
    v['tree9.rs']=t
    return v
if __name__=='__main__':build(sys.argv[1],setup(source()))
