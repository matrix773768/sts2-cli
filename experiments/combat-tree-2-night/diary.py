"""Merge the candidate and law options orthogonally. Diagnostic commits."""
from build1 import replace as patch
def apply(v,local):
    k="25..=30|32..=34|36..=39=>(8,false),"
    v=patch(v,k,k+"40..=44|46|49|51..=55=>(8,false),45|50=>(8,true),48=>(12,false),")
    v=patch(v,"matches!(self.mode,9|13|14|16|34)","matches!(self.mode,9|13|14|16|34|46|51)")
    v=patch(v,"if !matches!(mode,26..=31|35)","if !matches!(mode,26..=31|35|40..=55)")
    v=patch(v,"26=>0.13,27=>0.5,28=>1.8,","26|52=>0.13,27|40..=48|50|51=>0.5,28|53=>1.8,49|54=>0.29,55=>0.75,")
    v=patch(v,"slot.todo.push(((gain*1e12).round().max(1.)as i64,Reverse((i,v.win,REVISE))));","""let rank=if self.cfg.rotate(){-((slot.posted+1)as i64)}else{(gain*1e12).round().max(1.)as i64};
        slot.todo.push((rank,Reverse((i,v.win,REVISE))));""")
    v=patch(v,"if self.cfg.mode<36 || id==other","""let style=match self.cfg.mode{
            36..=39=>self.cfg.mode,
            41=>37,42|50|51|52|53|54|55=>38,43=>39,44=>36,
            _=>0,
        };
        if style<36 || id==other""")
    for s in ('==36','==39','>=38'):
        v=patch(v,'self.cfg.mode'+s,'style'+s)
    k='    proofs:Proofs2,'
    v=patch(v,k,k+"\n    last:[i64;9],")
    v=patch(v,'proofs:Proofs2::default(),','proofs:Proofs2::default(),last:[0;9],')
    k='    fn update(&mut self,mut i:usize,mut j:usize){'
    v=patch(v,k,k+"""
        let audit=self.cfg.flags&64!=0;
        let from=i;
        if audit{
            let n=&self.nodes[i];
            let ix=if i==0{j}else{n.root};
            self.last=[i as i64,j as i64,n.d as i64,ix as i64,n.win as i64,0,0,0,0];
        }""")
    k='            let old=node.win;node.select(self.cfg.mode==3);'
    v=patch(v,k,k+"""
            if audit{
                if i==from {
                    self.last[5]=node.win as i64;
                    let a=&node.acts[j];
                    self.last[7]=(a.hi-a.lo<1e-6)as i64;
                    self.last[8]=(node.hi-node.lo<1e-6)as i64;
                }
                if i!=0&&old!=node.win{self.last[6]+=1}
            }""")
    k='        let mut line=format!("U {what}'
    v=patch(v,k,"""        if self.cfg.flags&64!=0{
            let [owner,action,level,root,before,after,changes,closed,all]=self.last;
            println!("R2 {what} {owner} {action} {level} {root} {before} {after} {changes} {closed} {all}");
        }
"""+k)
    return v
