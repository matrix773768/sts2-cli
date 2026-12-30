"""Strictly local hooks, invoked only after the sealed tree finishes."""
from budgetenv import *
from build10 import once
energy="""
impl Environment {
    pub fn isolated_probe(&self,d:i32)->Self{
        assert!((0..=2).contains(&d));
        let mut copy=self.clone();
        let c=copy.rm.combat.as_mut().unwrap();
        c.player.energy+=d;
        copy
    }
}
"""
def host(x):
    x=once(x,'let mut queued=std::','let mut paid2=0usize;let mut queued=std::')
    x=once(x,'&proposal,&job["por"]["look"]','&proposal,&job["por"]["look"],&mut paid2')
    x=once(x,'let (change,receipt)=look10::compare','let (change,mut receipt)=look10::compare')
    x=once(x,'&& steps<=force_len);','&& (steps<=force_len || force_len==0));')
    x=once(x,'            log["look10"]=receipt;', '''            if cut==Some(steps)&&receipt["resource"]["phase"]=="forced" {
                look10::offline(d, &mut receipt,job["resalt_key"].as_u64().unwrap());
            }
            log["look10"]=receipt;''')
    return once(x,'assert_eq!(path.len(),1);\n                    queued.clear();expected=Value::Null;native=path[0];',
      '''assert!(!path.is_empty());
                    expected=Value::Null;
                    if path.len()==1{queued.clear();native=path[0];}
                    else{
                        assert_eq!(log["look10"]["resource"]["committed"],json!(path));
                        queued=path.into_iter().collect();
                    }''')
def render(s,tag):
    s=s.replace('\r\n','\n')
    s=once(s,'base:&[usize],cfg:&Value)','base:&[usize],cfg:&Value,paid2:&mut usize)')
    s=once(s,'    let chosen=(best!=0).then(||plans[best].path.clone());\n    (chosen,json!','    let mut receipt=json!')
    s=once(s,'"teststat":teststat}))','''"teststat":teststat});
    let mut path=plans[best].path.clone();
    if cfg["resource"].is_object()&&trials==10&&clipped==0{
        if let Some(note)=choose2(root,v,step,&plans,best,&outcomes,choices,salt,&cfg["resource"],paid2,&mut path){
            receipt["resource"]=note;
        }
    }
    ((path!=plans[0].path).then_some(path),receipt)''')
    ranking='shortlist.rs' if tag=='b3' else 'matchcost.rs'
    return s+'\n'+(HOME/'reserve.rs').read_text('utf8')+'\n'+(HOME/ranking).read_text('utf8')
