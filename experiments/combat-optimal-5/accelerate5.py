"""Extra offline variant. Replaceable transpositions cache complete deterministic decisions."""
from reach5 import *
import mathbuild
def compile_cache(tag,limbs,log,second=False):
    plain=mathbuild.generate
    def transform(n,modules):
        body=plain(n,modules)
        mods=[
         ('struct Engine{','const CACHE_LOG:u32='+str(log)+';\n'+(HOME/'cache5.rs').read_text('utf8')+'\nstruct Engine{\n    recent:Buckets,'),
         ('let mut engine=Engine{game','let mut engine=Engine{recent:Buckets::new(),game'),
         ('self.nodes+=1;\n        if self.nodes>self.limit', '''let key=(s,t,r);
        let bucket=Buckets::address(&key);
        let enable=self.mode==0||self.mode==3;
        if enable{
            if let Some(ans)=self.recent.get(bucket,&key){return Ok(ans)}
        }
        self.nodes+=1;
        if self.nodes>self.limit'''),
         ('Ok((best,choice))','if enable{self.recent.put(bucket,key,best,choice)}\n        Ok((best,choice))'),
         ('engine.table.len(),engine.lookups,engine.bags.len()','engine.table.len(),engine.lookups+engine.recent.hits,engine.bags.len()')]
        if second:
            mods.extend([
                ('struct FloorReader{','struct FloorReader{\n    saves:HashMap<Key,U>,'),
                ('let mut a=FloorReader{game','let mut a=FloorReader{saves:HashMap::default(),game'),
                ('self.visited+=1;', '''if let Some(&v)=self.saves.get(&(s,t,r)){return Ok(v)}
        self.visited+=1;'''),
                ('assert_ne!(best,INF);\n        Ok(best)','''assert_ne!(best,INF);
        if self.saves.len()>=55000{self.saves.clear()}
        self.saves.insert((s,t,r),best);
        Ok(best)''')])
        for a,b in mods:
            assert body.count(a)==1,a
            body=body.replace(a,b)
        return body
    mathbuild.generate=transform
    try:mathbuild.build(tag,limbs)
    finally:mathbuild.generate=plain
def measure(tag,root,source,depth,mode,limit=35000000,cap=850000):
    f=real(root);g=Game(f);s=g.init
    out=J/f'accel/{tag}/{root}/{depth}-{mode}/{source}.json'
    if out.exists():return read(out)
    safe(8e9)
    if ram()[1]<5e9:raise ValueError('memory limit')
    m=Machine(source);a=stamp(m)
    v=m.solve(g,s,depth,mode,limit,cap,0)
    b=stamp(m);m.close()
    q=dict(ver=source,body=m.meta['src'],public=sha(raw(f)),root=root,depth=depth,mode=mode,cpu=b[1]-a[1],wall=b[0]-a[0],peak=b[2],limit=limit,cap=cap,solve=v,at=now())
    store(out,q)
    return q
def pilot(tag,versions):
    # Include tiny and moderate cases, and bottlenecks observed on the development split.
    designs=[(113,5),(32345,3),(18650,3),(12137,2),(28066,1),(23434,1),(14170,2),(15498,2),(28066,2),(18658,3),(962,4),(5946,4),(5938,3)]
    for mode in [0,3]:
        for ix,(root,t)in enumerate(designs):
            rows=[]
            for ver in versions[::1 if (ix+mode)%2==0 else -1]:
                q=measure(tag,root,ver,t,mode,35000000 if mode==0 else 9000000)
                v=q['solve']
                rows.append((v.get('lo'),v.get('up'),v.get('act')))
                print(mode,root,t,ver,v.get('stop','ok'),v.get('nodes'),v.get('memo'),q['cpu']//1000000,q['peak']//1000000,now(),flush=True)
            assert len(set(x for x in rows if x[0]is not None))<=1
if __name__=='__main__':
    if sys.argv[1]=='build':compile_cache(sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),len(sys.argv)>5)
    if sys.argv[1]=='pilot':pilot(sys.argv[2],sys.argv[3:])
