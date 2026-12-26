"""Exact policy lifting check outside any timing or online evaluation."""
from subset5 import *
import mmap
import compare5
def compile_lift():
    src=read(J/'snap/lift.gz')
    def generate(n,modules):
        full=J/'build/m15a/math.rs'
        assert hashfile(full)==read(full.parent/'meta.json')['src']
        v=full.read_text('utf8')
        for a,b in [
         ('struct Reader {',src['lift5.rs']+'\nstruct Reader {\n    projection:Compact, used:HashMap<Key,bool>,'),
         ('let key=(s,t,r);\n','let view=(self.projection.obs(s),t,r);let key=if self.projection.concrete{(s,t,r)}else{view};\n'),
         ('Some(*self.paths.get(&key).ok_or("absent-action")?)','{self.used.insert(view,true);Some(self.projection.lift(*self.paths.get(&view).ok_or("absent-action")?))}'),
         ('Reader{game,n:0','Reader{projection:Compact::parse(x,game.n),used:HashMap::default(),game,n:0'),
         ('reader.paths.len()!=reader.table.len()','reader.paths.len()!=reader.used.len()')]:
            assert v.count(a)==1,(a,v.count(a))
            v=v.replace(a,b)
        return v
    mathbuild.generate=generate
    mathbuild.build('liftA',32,['lift5.rs'])
def lookup(w,key):
    pref=(line(key)+' ').encode()
    i=0;j=len(w)
    while i<j:
        mid=(i+j)//2
        p=w.rfind(b'\n',i,mid)+1 if mid>i else i
        p=max(p,i)
        end=w.find(b'\n',p)
        v=w[p:end]
        if v.startswith(pref):return int(v[len(pref):])
        if v<pref:i=end+1
        else:j=p
    raise KeyError(key)
def verify(p):
    v=read(p);root=p.parent
    if v['status']!='complete' or (root/'lifted.json').exists():return
    f=real(v['k'])
    g=Quotient(f,v['task']['action_set']);t=v['depth']
    witness=root/v['file']
    assert hashfile(witness)==v['witness']
    r,b,c=g.units(t)
    proofs=[]
    for detail in [0,1]:
        m=Machine('liftA',root)
        z=stamp(m)
        ceiling=1350000 if detail else max(1350000,v['check']['states']+10)
        res=m.call(g.o,'inspect',g.o.init,t,r,b,c,ceiling,ceiling,0,v['file'],int(bool(g.pick['pot'])),detail,*g.smask,*g.labels)
        end=stamp(m);m.close()
        record=dict(concrete=detail,peak=end[2],cpu=end[1]-z[1],wall=end[0]-z[0],at=now(),src=m.meta['src'])
        if res[0]=='stop':
            assert detail==1 and res[1]=='reader-cap',(v['k'],detail,res)
            record.update(stop=res[1])
        else:
            x,y,n,e,ns=res
            assert int(y,16)==(b*c**r)**t
            val=str(Fraction(int(x,16),int(y,16)))
            assert val==v['check']['value']
            assert (int(n)>=v['check']['states'] if detail else int(n)==v['check']['states'])
            record.update(states=int(n),edges=int(e),value=val)
        proofs.append(record)
        if not detail and g.labels==list(range(len(g.labels)))and not g.o.count[27]:break
    with witness.open('rb')as fin,mmap.mmap(fin.fileno(),0,access=mmap.ACCESS_READ)as w:
        def replay():
            m=Machine('m15a');lab=Probe('g3');horizon=t;credit=r
            def choose(o,s,z,menu,n):
                nonlocal horizon,credit
                assert o.code==g.o.code
                a=lookup(w,(*g.encode(s)[:m.width],horizon,credit))
                act=g.lift(a);assert act in menu
                _,d,u,_,_=z.step(o,s,act)
                if u:horizon-=1;credit=r
                elif d:credit-=1
                return act,dict(policy=a)
            try:return compare5.play(lab,m,prefix(v['k']),choose)
            finally:m.close();lab.close()
        cold=replay();assert cold==replay()
    store(root/'lifted.json',dict(at=now(),witness=v['witness'],proofs=proofs,cold=cold))
    print(v['k'],v['task']['level'],[q.get('states')for q in proofs],cold['loss'],cold['dead'],now(),flush=True)
def run(tag):
    for p in (J/f'subsets/{tag}').glob('*/*/*/checked.json'):
        if left()<2400:return
        if ram()[1]<7e9:return
        verify(p)
if __name__=='__main__':
    if sys.argv[1]=='build':compile_lift()
    else:run(sys.argv[1])
