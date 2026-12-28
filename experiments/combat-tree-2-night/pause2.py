"""Post-transfer study knobs. Tier zero is byte-compatible on original inputs."""
from tnenv import *
from build1 import replace as patch
def apply(v,local):
    k='impl Config2{'
    v=patch(v,k,local('pause')+'\n'+k)
    v=patch(v,'mode:u8,por:usize,leaf:usize,depth:usize,groups:usize,fuel:u64','study:usize,mode:u8,por:usize,leaf:usize,depth:usize,groups:usize,fuel:u64')
    v=patch(v,'Self{mode,por:w%100,leaf:w/100,','Self{study:w/1000,mode,por:w%100,leaf:w/100%10,')
    k='let menu=if root&&self.cfg.mode>=5{slate'
    v=patch(v,k,'let menu=if root&&self.cfg.study&6!=0{options_first(&mut self.data.p,s,menu,self.cfg.study)}else{menu};\n        '+k)
    k='self.through.push(f);\n            if only{1}else{2}'
    v=patch(v,k,'''self.through.push(f);
            let c=if only{1}else{2};
            if self.pause_draw(id,f,c){return Some(4+c)}
            c''')
    k='if self.states[q.id].route==4{slots.push(NIL);continue}'
    v=patch(v,k,'if self.states[q.id].route>=4{slots.push(NIL);continue}')
    k='if v.hi==0. || v.price()<1. {return 0}'
    v=patch(v,k,'if self.states[v.id].route>=5{return 0}\n        '+k)
    k='let real=v.free()&&self.cfg.mode!=3;'
    v=patch(v,k,'''match self.states[v.id].route{5=>rec.forced+=w,6=>rec.policy+=w,_=>()}
                '''+k)
    return v
