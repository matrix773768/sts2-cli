"""Stratify the first nondegenerate chance frontiers, then allocate paid probes."""
from buildonline import *
def wave(v):
    x=v['math12.rs'];w=v['wide12.rs']
    w=once(w,'pub struct Store{','''pub struct Store{
 pub mid_ss:std::collections::HashMap<usize,f64>,
 pub layout_ss:u64,pub pick_ss:u64,pub batch_ss:usize,
 pub wide_ss:usize,pub broad_ss:bool,''')
    w=once(w,'Store{mode_d:', '''Store{mid_ss:Default::default(),broad_ss:false,
        layout_ss:crate::math12::solver::opt_d("SS1_LAYOUT",0),
        pick_ss:crate::math12::solver::opt_d("SS1_PICK",0),
        batch_ss:crate::math12::solver::opt_d("SS1_K",3).clamp(1,48)as usize,
        wide_ss:crate::math12::solver::opt_d("SS1_WIDTH",12).clamp(1,48)as usize,mode_d:''')
    w=once(w,' pub fn law(&mut self,idx:usize)->Res<Vec<Row>>{',''' pub fn law(&mut self,idx:usize)->Res<Vec<Row>>{
    if self.layout_ss>0&&self.broad_ss{
        assert!(self.mode_d&8==0);
        return self.regular_ss(idx,self.wide_ss)
    }''')
    w+='\n'+(HOME/'layout.rs').read_text('utf8')
    x=once(x,'fn opt_d(name:&str,','pub(crate) fn opt_d(name:&str,')
    x=once(x,'struct Node2{','struct Node2{plan_ss:f64,')
    x=once(x,'let mut node=Node2{id,','let mut node=Node2{plan_ss:0.,id,')
    x=once(x,'let (law,rep)=self.retrieve(id,f)?;','''if let Some(pool)=&mut self.pool12{pool.broad_ss=p>=1.-1e-10;}
        let (law,rep)=self.retrieve(id,f)?;''')
    x=once(x,'            batch.push(q)\n        }\n        self.can()?;', '''            batch.push(q)
        }
        if self.pool12.as_ref().is_some_and(|w|w.pick_ss>0){self.post_ss(i,&batch);}
        self.can()?;''')
    x=once(x,'let mut gain=mass*scale*approx*harm/(0.67+cost.sqrt()).powf(0.75);',
      '''let mut gain=mass*scale*approx*harm/(0.67+cost.sqrt()).powf(0.75);
            // Complete the whole three-action quote near this decision
            // boundary. Do not pass this priority to later chance events.
            if k==NIL&&v.plan_ss>0.{
                let base=2.5+(v.price().max(0.)*0.001).min(26.)*0.38+t*0.22+danger;
                gain=gain.max(v.plan_ss*base);
            }''')
    x=once(x,'pub(super) fn execute(){',(HOME/'select.rs').read_text('utf8')+'\npub(super) fn execute(){')
    v['wide12.rs']=w;v['math12.rs']=x
    return v
if __name__=='__main__':build(sys.argv[1],wave(patch(source())))
