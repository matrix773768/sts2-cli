from pair4 import *
# In O0 and O3 the enemy clock uniquely fixes elapsed turns.
# Retain exact smaller-horizon results and rescale by an integer.
# Entry pointers rather than big numbers travel during hash-table growth.
def cached(tag):
    code=source3('k'+tag[1:])
    code=code.replace('pre:HashMap<(u8,G,B),V>,','''pre:HashMap<(G,B),u32>,slabs:Vec<Vec<(u8,V)>>,base:u64,''')
    code=code.replace('Self{a,pre:', 'Self{a,slabs:Vec::new(),base:2*H*mid[3],pre:')
    code=code.replace('if let Some(&z)=self.pre.get(&(t,g,b)){self.stats[1]+=1;return z}', '''assert!(matches!(g.i,7|19));
        let idx=self.pre.get(&(g,b)).copied();
        if let Some(p)=idx{
            let slot=&mut self.slabs[(p>>13)as usize][(p&8191)as usize];
            let (d,z)=*slot;
            if d==t{self.stats[1]+=1;return z}
            if d<t && z.l==z.u{
                self.stats[1]+=1;
                let mut x=z.l;
                for _ in d..t{x=x.mul(self.base)}
                let r=V{l:x,u:x,m:ZERO};*slot=(t,r);return r
            }
        }''')
    code=code.replace('self.pre.insert((t,g,b),z);z','''if let Some(p)=idx{
            self.slabs[(p>>13)as usize][(p&8191)as usize]=(t,z)
        }else{
            let p=self.pre.len();assert!(p<10_000_000);
            if (p&8191)==0{self.slabs.push(Vec::with_capacity(8192))}
            self.slabs.last_mut().unwrap().push((t,z));
            assert!(self.pre.insert((g,b),p as u32).is_none())
        }
        z''')
    code=code.replace('let z=dp.as_mut().unwrap();assert_eq!(z.a,x[1]);','''let z=dp.as_mut().unwrap();assert_eq!(z.a,x[1]);
        if x[0]==0&&z.unit.len()<=t as usize{
            z.stats=[0;10];
            while z.unit.len()<=t as usize{
               let more=z.unit.last().unwrap().mul(z.base);more.mul(100000);z.unit.push(more);
            }
        }''')
    assert 'slabs.last_mut' in code
    return code
def make_cache(tag):
    f=K/f'build/{tag}.rs';put(f,cached(tag).encode())
    compile_fast(tag,str(f.with_suffix('')))
if __name__=='__main__':
    for tag in sys.argv[1:]:make_cache(tag)
