"""Third and fourth controls: conditional menu for each eligible discount,
and a delay that depends only on currently visible probability support."""
from tnenv import *
from build1 import replace as patch
def apply(v):
    v=patch(v,'if self.cfg.study&1==0 ||','if self.cfg.study&17==0 || (self.cfg.study&1==0 && self.wave_size<24) ||')
    v=patch(v,"    proofs:Proofs2,","    wave_size:usize,proofs:Proofs2,")
    v=patch(v,"proofs:Proofs2::default(),last:","wave_size:0,proofs:Proofs2::default(),last:")
    v=patch(v,"            for row in wave{\n                match self.route",'''            self.wave_size=wave.len();
            for row in wave{
                match self.route''')
    v=patch(v,'if root&&self.cfg.study&6!=0{options_first','if (root&&self.cfg.study&14!=0 || s.x[CHOICE]==INSANITY && self.cfg.study&8!=0){options_first')
    v=patch(v,'if study&2==0 ||','if study&10==0 ||')
    v=patch(v,'if let Some(after)=inventory(p,m.state,1,180){','''if let Some(mut after)=inventory(p,m.state,1,180){
            if study&8!=0{
                // With a deterministically selected card, branch on target
                // of that card before any further follow up. No post-draw
                // actions can enter this proposal. Include a kill and
                // protect against filtering a unique free card by rank.
                let reduced=m.state;
                let copy=g.n;
                assert!(copy<16);
                let view=generation_view(g,&reduced).expect("reduced cost");
                let here=view.as_ref().unwrap_or(g);
                let mut legal2=[0;96];
                let n=legal(here,reduced,&mut legal2);
                for &hit in &legal2[..n]{
                    if !matches!(por_slots(hit,&reduced),Some((j,_))if j==copy){continue}
                    let follow=play(here,reduced,hit);p.w.edges+=1;
                    if stop_at(&follow){
                        add_distinct(&mut after,short_front(follow,hit));
                    }else if let Some(zs)=inventory(p,follow.state,1,180){
                        for mut z in zs{
                            if z.len>=CAP-1{continue}
                            z.path=(z.path<<8)|u128::from(hit);z.len+=1;z.spent+=u32::from(follow.cost);
                            add_distinct(&mut after,z);
                        }
                    }
                }
            }''')
    return v
