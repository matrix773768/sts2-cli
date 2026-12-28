"""Optional law sharing, with separate scheduling of new inner proposals."""
from build1 import replace as patch
def apply(v,local):
    def after(k,s):
        nonlocal v
        v=patch(v,k,k+'\n'+s)
    v=patch(v,"7|13|17|21=>","25..=30|32..=34|36..=39=>(8,false),31|35=>(8,true),7|13|17|21=>")
    v=patch(v,"matches!(self.mode,9|13|14|16)","matches!(self.mode,9|13|14|16|34)")
    after("struct Search2<'a>{","    store:Bank2,")
    after("first:Instant::now(),data:setup(g,s,net,false),cfg,z:Watch2::default(),por:PorStats::default(),","            store:Bank2::default(),")
    v=patch(v,'        let law=self.law2(id,f)?;\n        let rep=self.representatives(&law);',
            '        let (law,rep)=self.retrieve(id,f)?;')
    after('        slot.stamp=self.z.commits;slot.kids=v;',"""        if self.cfg.mode>=25{
            let node=&self.nodes[i];let f=node.acts[j].f;
            self.store.reuse.entry((node.id,f.path,f.len)).or_insert((i,j));
        }""")
    after("struct Track2{todo:BinaryHeap<Job2>,used:u64,posted:u64,pops:usize,refines:usize}",local('bough'))
    after('            }else if self.nodes[i].d<self.cfg.depth{',
          '                n+=self.reserve(q,i);')
    after('            self.z.order+=at.elapsed().as_nanos();\n            let a=&self.nodes[i].acts[j];',
          """            if k==REVISE{
                if self.renew(&mut q,i).is_none(){self.z.abort+=1;break}
                q[leader].used+=self.z.fuel-charge;
                q[leader].pops+=1;
                continue
            }""")
    after('        println!("ZC {}",self.key.collisions);',"""        if self.cfg.mode>=25{
            let b=&self.store;
            println!("J2 {} {} {} {} {} {} {} {} {}",b.reuse.len(),b.hits,b.saved,b.tried,b.made,b.added,b.win,b.trials,b.expense)
        }""")
    return v
