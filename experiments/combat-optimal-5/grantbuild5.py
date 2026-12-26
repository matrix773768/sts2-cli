"""Isolate the two generation studies from the single-deck adapter."""
import mathbuild,sys
PATCHES=[
('''            assert_eq!(s.x[CHEAP],0);
            let mut rows=vec![];''','''            let mut rows=vec![];'''),
('''                let mut y=s;take(&mut y.h,j);merge(&mut rows,y,w)''','''                let mut y=s;take(&mut y.h,j);
                if s.x[CHEAP]==1+j as u8{
                    // Exactly one free copy, the other copies keep the flag in hand.
                    if verify{if tagged_seen{merge(&mut rows,y,w);continue}tagged_seen=true}
                    if w>1{merge(&mut rows,y,w-1)}
                    y.x[CHEAP]=0;merge(&mut rows,y,1);
                }else{expire_grant(&mut y,j);merge(&mut rows,y,w)}'''),
('''            if s.x[ASH]>0{s.x[ASH]+=1}
            for (j,w) in items(s.h,verify){''','''            if s.x[ASH]>0{s.x[ASH]+=1}
            let mut tagged_seen=false;
            for (j,w) in items(s.h,verify){'''),
('if id==FIEND{z.h=0}','if id==FIEND{z.h=0;z.x[CHEAP]=0;z.x[SKILL_GRANT]=0;z.x[POWER_GRANT]=0}'),
('let mut y=s;take(&mut y.h,j);add(&mut y.r,k);','let mut y=s;take(&mut y.h,j);expire_grant(&mut y,j);add(&mut y.r,k);'),
]
def build(tag,n):
    orig=mathbuild.generate
    def special(n,modules):
        code=orig(n,modules)
        for a,b in PATCHES:
            assert code.count(a)==1,a
            code=code.replace(a,b)
        return code
    mathbuild.generate=special
    mathbuild.build(tag,n)
if __name__=='__main__':build(sys.argv[1],int(sys.argv[2]))
