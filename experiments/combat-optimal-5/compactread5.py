"""Additional independent full-state verification under a separate cap."""
import lift5
from lift5 import *
from proof5 import audit
def compile_full():
    def generate(n,mods):
        p=J/'build/liftA/math.rs'
        assert hashfile(p)==read(p.parent/'meta.json')['src']
        s=p.read_text('utf8')
        for a,b in [('PartialEq,Eq,Debug)]\nstruct U','PartialEq,Eq,Debug,Hash)]\nstruct U'),
                    ('struct Reader {',(HOME/'compactread5.rs').read_text('utf8')+'\nstruct Reader {'),
                    ('table:HashMap<Key,U>', 'table:LargeReader'),
                    ('cap,table:HashMap::default(),paths:', 'cap,table:LargeReader::new(),paths:')]:
            assert s.count(a)==1,a;s=s.replace(a,b)
        return s
    mathbuild.generate=generate
    mathbuild.build('liftB',32,['compactread5.rs'])
def upgrade(p):
    v=read(p)
    if v['status']!='reader-cap':return p
    out=p.with_name('supplement.json')
    if not out.exists():
        g=Quotient(real(v['k']),v['task']['action_set'])
        m=Machine(v['name'],p.parent)
        w=audit(m,g,g.init,v['depth'],0,3150000,v['file'])
        m.close()
        assert w['states']==v['result']['proof']and w['value']==v['result']['up']
        v.update(status='complete',check=w,at2=now(),original=hashfile(p))
        store(out,v)
    if not (p.parent/'lifted.json').exists():lift5.verify(out)
    return out
def verify_all(seconds):
    until=time.monotonic()+seconds
    todo=[]
    for p in (J/'subsets/q1').glob('*/*/*/checked.json'):
        v=read(p)
        if v['status']not in ['reader-cap','complete']:continue
        todo.append((v['status']!='reader-cap',v['result']['proof'],p))
    seen=0
    for _,_,path in sorted(todo):
        while ram()[1]<11e9 and left()>5500 and time.monotonic()<until:time.sleep(25)
        if left()<=5500 or time.monotonic()>=until:return
        safe(15e9)
        p=upgrade(path);v=read(p);t=v['depth']
        old=read(p.with_name('lifted.json'))
        if 'stop'not in old['proofs'][-1]and seen>=3:continue
        dest=p.with_name('concrete.json')
        seen+=1
        if dest.exists():continue
        g=Quotient(real(v['k']),v['task']['action_set'])
        r,b,c=g.units(t)
        m=Machine('liftB',p.parent)
        ceiling=14700000
        a=stamp(m)
        res=m.call(g.o,'inspect',g.o.init,t,r,b,c,ceiling,ceiling,0,v['file'],int(bool(g.pick['pot'])),1,*g.smask,*g.labels)
        end=stamp(m);m.close()
        proof=dict(ceiling=ceiling,at=now(),peak=end[2],cpu=end[1]-a[1],wall=end[0]-a[0],reader=m.meta['src'],version='liftB',witness=hashfile(p.parent/v['file']))
        if res[0]=='stop':
            assert res[1]=='reader-cap'
            proof['stop']=res[1]
        else:
            num,den,n,e,ns=res
            assert int(den,16)==(b*c**r)**t
            val=str(Fraction(int(num,16),int(den,16)))
            assert val==v['check']['value']and int(n)>=v['check']['states']
            proof.update(value=val,states=int(n),edges=int(e))
        store(dest,proof)
        print(v['k'],v['task']['level'],proof.get('states'),proof['peak']//1000000,now(),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='build':compile_full()
    else:verify_all(int(sys.argv[1]))
