from context25 import *
from kbuild25 import build,edit,overlay
def adapt(src,profile):
    overlay(src,profile)
    f=src/'src/bin/front.rs'
    x=edit(f.read_text('utf8'),'pub kernel:u64,','pub lower:Option<i32>,pub kernel:u64,')
    x=edit(x,'Self{kernel:c','Self{lower:c["lethal_goal"].as_i64().map(|n|n as i32),kernel:c')
    x=edit(x,'m.visited=h;m.states=pool.len();m.unsupported=self.unsupported;\n', '''m.visited=h;m.states=pool.len();m.unsupported=self.unsupported;
        // Public target acts *before* any native choices are final. Potions and approximate
        // resource transitions affect the proposal only. Do not certify projected wins.
        if let Some(target)=o.lower{
            for v in endings.iter_mut(){
                if !v.kill && !v.barrier{
                    let r=v.node.r;
                    let need=(target-(r.strength-self.init.strength)*2
                        -if r.vul>1{(self.hp-target).max(0)/3}else{0}).max(0);
                    let gap=(need-r.damage).max(0);
                    v.score+=if gap==0{1200+v.saved*74-v.paid*360}else{-gap*55};
                }
            }
        }\n''')
    x=edit(x,'add(ids[0]);\n        for paid','''add(ids[0]);
        if o.lower.is_some(){for &i in ids.iter().filter(|&&i|!endings[i].kill&&!endings[i].barrier).take(6){add(i)}}
        for paid''')
    f.write_text(x,'utf8')
if __name__=='__main__':build(DL,sys.argv[1],adapt)
