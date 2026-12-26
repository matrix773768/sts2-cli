"""Forced policy reader for large witnesses. One preallocated full-key
map. An action and a one-based index into the exact price vector. Zero means
unvisited. Audit in full, then use the sorted text file for cold replay."""
from replay5 import *
import mmap
def build():
    def gen(n,modules):
        d=J/'build/nxp16'
        assert hashfile(d/'math.rs')==read(d/'meta.json')['src']
        g=(d/'math.rs').read_text('utf8')
        pos=g.index('struct Reader {')
        base,src=g[:pos],g[pos:]
        for a,b in [
          ('table:HashMap<Key,U>, paths:HashMap<Key,u8>,','table:Vec<U>, paths:HashMap<Key,(u8,u32)>,'),
          ('if let Some(&v)=self.table.get(&key){return Ok(v)}','let &(act,p)=self.paths.get(&key).ok_or("absent-action")?; if p!=0{return Ok(self.table[(p-1)as usize])}'),
          ('let a=if self.forced{Some(*self.paths.get(&key).ok_or("absent-action")?)}else{None};','let a=Some(act);'),
          ('self.table.insert(key,result);','self.table.push(result);let entry=self.paths.get_mut(&key).unwrap(); assert_eq!(entry.1,0);entry.1=self.table.len().try_into().unwrap();'),
          ('table:HashMap::default(),paths:HashMap::default(),','table:Vec::with_capacity(cap),paths:{assert!(file!="-");let mut m=HashMap::default();m.reserve(cap);m},'),
          ('reader.paths.insert(key,num(&mut l))','reader.paths.insert(key,(num(&mut l),0))')]:
            assert src.count(a)==1,(a,src.count(a))
            src=src.replace(a,b)
        return base+src
    mathbuild.generate=gen
    mathbuild.build('bulk16',16)
class Index:
    def __init__(self,d,n):
        self.inp=(d/'policy.txt').open('rb')
        self.b=mmap.mmap(self.inp.fileno(),0,access=mmap.ACCESS_READ)
        self.n=n
    def __len__(self):return self.n
    def __getitem__(self,key):
        needle=' '.join(map(str,key)).encode()+b' '
        l,r=0,len(self.b)
        while l<r:
            m=(l+r)//2
            j=self.b.rfind(b'\n',l,m)+1
            j=max(j,l)
            end=self.b.find(b'\n',j)
            assert end>j
            line=self.b[j:end]
            if line.startswith(needle):return int(line[len(needle):])
            if line<needle:l=end+1
            else:r=j
        raise KeyError(key)
def walk(p):
    d=p.parent;x=read(p);v=x['case'];k=v['k'];t=v['depth']
    if (d/'bulk.json').exists():return
    assert x['policy']==hashfile(d/'policy.txt')and sha(raw(real(k)))==v['frame']
    n=x['boolean']['proof']
    assert n<11400000 and width5(Game(real(k)),t,0)in (8,16)
    while ram()[1]<11800000000 and left()>2590:time.sleep(6)
    if left()<2590:return
    m=Machine('bulk16',d);g=Game(real(k))
    try:z=proof5.audit(m,g,g.init,t,0,n+1,'policy.txt')
    finally:m.close()
    assert z['states']==n and F(z['value'])>=F(v['lower'])
    qa=read(d/'review.json')if (d/'review.json').exists()else x['audit']
    if 'value'in qa:assert z['value']==qa['value']
    x['audit']=z
    file=d/'index-native.gz'
    if not file.exists():
        src=inspect.getsource(ac.check)
        s='def check(k):\n'+src[src.index('    f=real(k)'):src.index('    moves={}')]
        s+='    moves=Index(d,n)\n'+src[src.index('    assert len(moves)'):]
        s=s.replace("x['exact']","x['audit']").replace('attaincheck5.py','bulk5.py').replace('native.gz','index-native.gz')
        env=dict(vars(ac),d=d,x=x,t=t,n=n,Index=Index)
        exec(s,env)
        env['check'](k)
    if (d/'native.gz').exists():assert read(file)['run']==read(d/'native.gz')['run']
    store(d/'bulk.json',dict(price=z,key=k,at=now(),native=hashfile(file),reader=hashfile(HOME/'bulk5.py')))
    print(k,z,now(),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='build':build()
    if sys.argv[1]=='go':
        for k in sys.argv[2:]:walk(J/f'relaxed/brief/{k}/fast16/result.json')
