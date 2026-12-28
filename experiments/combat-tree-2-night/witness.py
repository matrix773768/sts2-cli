"""Insert an optional check of zero-cost witnesses before group fill."""
from build1 import replace as patch
def apply(v,local):
    v=patch(v,"struct Search2<'a>{",local('witness')+"\nstruct Search2<'a>{\n    proofs:Proofs2,")
    v=patch(v,"store:Bank2::default(),","store:Bank2::default(),proofs:Proofs2::default(),")
    k='        for (a,src)in law.into_iter().zip(rep){'
    v=patch(v,k,k+'\n            let src=self.safer(a.id,src)?;')
    k='        println!("ZC {}",self.key.collisions);'
    v=patch(v,k,k+"""
        if self.cfg.mode>=36{
            let a=&self.proofs;
            println!("W2 {} {} {} {} {} {}",a.known,a.requests,a.proved,a.denied,a.open,a.edges)
        }""")
    return v
