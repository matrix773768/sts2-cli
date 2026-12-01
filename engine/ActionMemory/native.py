"""Insert inference at two points in the independently copied REP-5 backbone."""
from build import once

def integrate(s):
    s=once(s,"        let input = Input::build","        let encoding=stamp();\n        let input = Input::build")
    s=once(s,"pub struct Net {",'include!("action_memory.rs");\npub struct Net {\n    memory: Option<Memory>,\n    mask_strategy: bool,')
    s=once(s,"            mode,\n            rounds,",'''            memory: Memory::load(&w),
            mask_strategy: w.doc["mask_strategy"]==true,
            mode,
            rounds,''')
    s=once(s,"        let mut msg = vec![[0.; H]; n];","""        measured(0,encoding);
        let local = if outside {None} else {self.memory.as_ref().map(|m| {
            let mut selected=vec![false;n];
            let mut entity=x.clone();
            let mut offset=0;
            for i in 0..n {
                let zone=p.ids[offset+1];
                selected[i]=(3..=5).contains(&p.groups[i]) || matches!(zone,7054|7056|7057|7058);
                if zone==7041 {
                    let mut numbers=input.num[i];
                    numbers[24..27].fill(0.);
                    let mut z=self.identity[input.id[i] as usize];
                    add(&mut z,&self.cat.run(&cats[i]),1.);
                    add(&mut z,&self.num.run(&numbers),1.);
                    add(&mut z,&self.static_proj[p.static_rows[i] as usize],1.);
                    entity[i]=z.map(f32::tanh);
                }
                offset=p.ends[i] as usize;
            }
            m.prepare(entity,selected)
        })};
        let mut msg = vec![[0.; H]; n];""")
    s=once(s,"        let ac = self.global.run(","""        let mut actor_pool=pooled;
        if self.mask_strategy && !outside {
            for group in [1usize,2] {actor_pool[group*(H+1)..(group+1)*(H+1)].fill(0.);}
        }
        let ac = self.global.run(""")
    s=once(s,"self.ac0.run(&pooled)","self.ac0.run(&actor_pool)")
    return once(s,"let a = (if outside {&self.outside_actor} else {&self.actor}).run(&z.map(f32::tanh)).map(f32::tanh);","""let mut ah=(if outside {&self.outside_actor} else {&self.actor}).run(&z.map(f32::tanh));
            if let (Some(m),Some(cache))=(&self.memory,&local){add(&mut ah,&m.action(cache,&cats[n+i],s,d),1.);}
            let a=ah.map(f32::tanh);""")
