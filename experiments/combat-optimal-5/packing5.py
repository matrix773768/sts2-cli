"""Lossless cache experiment. Offline proof search only."""
from accelerate5 import *
def pack_build(ver,width):
    plain=mathbuild.generate
    def generate(n,modules):
        body=plain(n,modules)
        for a,b,count in [
         ('PartialEq,Eq,Debug)]\nstruct U','PartialEq,Eq,Debug,Hash)]\nstruct U',1),
         ('struct Engine{',(HOME/'packing5.rs').read_text('utf8')+'\nstruct Engine{',1),
         ('table:HashMap<(State,u8,u8,u8,u8,usize,bool),Bounds>','table:Economy',1),
         ('let key=(s,n,t,credit,m.intents,m.after,m.turn);','let key=record(&(s,n,t,credit,m.intents,m.after,m.turn));',1),
         ('if let Some(&v)=self.table.get(&key){self.lookups','if let Some(v)=self.table.get(&key){self.lookups',1),
         ('if self.table.len()>=self.cap{return Err("memo")}','if self.bags.len()>45000{self.bags.clear()}',1),
         ('table:HashMap::default(),bags:HashMap::default()','table:Economy::new(cap),bags:HashMap::default()',1),
         ('values:HashMap<BeforeKey,U>','values:Slices',1),
         ('if self.values.len()>=self.cap{return Err("floor-cache")}','',2),
         ('values:HashMap::default()','values:Slices::new(cap)',1)]:
            assert body.count(a)==count,(a,body.count(a))
            body=body.replace(a,b)
        return body
    mathbuild.generate=generate
    try:compile_cache(ver,width,16,True)
    finally:mathbuild.generate=plain
def pilot2(tag,ver):
    for k,t in [(113,5),(11345,3),(5946,3),(32329,4),(19929,4),(6570,4),(12137,2),(14170,2),(28850,3),(932,2),(22362,1),(6978,1)]:
        parts=[]
        for name in (['m19',ver]if k%2 else [ver,'m19']):
            v=measure(tag,k,name,t,0,50000000,1700000)
            w=v['solve']
            parts.append((w.get('lo'),w.get('up'),w.get('act')))
            print(k,t,name,w.get('stop','ok'),w.get('nodes'),w.get('memo'),v['cpu']//1000000,v['peak']//1000000,now(),flush=True)
        assert len(set(a for a in parts if a[0]is not None))<=1
    store(f'accel/{tag}/tested.json',dict(ver=ver,at=now()))
if __name__=='__main__':
    if sys.argv[1]=='build':
        for width in (8,16,32):pack_build('eco'+str(width),width)
    else:pilot2('mem1','eco32')
