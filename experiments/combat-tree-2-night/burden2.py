"""Individual support forecast to avoid a forced cross-product before it starts."""
from tnenv import *
from build1 import replace as patch
def apply(v,local):
    key="impl Search2<'_>{\n    fn pause_draw"
    v=patch(v,key,local('burden')+'\n'+key)
    v=patch(v,'if self.cfg.study&17==0 || (self.cfg.study&1==0 && self.wave_size<24) || self.cfg.por==0',
        'if self.cfg.study&113==0 || self.cfg.por==0')
    k='assert!(matches!(category,1|2));'
    v=patch(v,k,k+'''
        if self.cfg.study&1==0{
            if self.cfg.study&16!=0{
                if self.wave_size<24{return false}
            }else{
                if self.wave_size<4||self.stop==0{return false}
                if self.cfg.study&64!=0 && self.z.attempt>1{return false}
                let cost=expected_rows(&f.m)*(self.wave_size as u64)*930;
                if cost<self.stop/2{return false}
            }
        }''')
    return v
