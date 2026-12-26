"""Auxiliary calibration only. At the observed tie, compare retaining the
automatic revive with discarding it. No change to original development traces."""
from batch5 import *
from reach5 import layer,width5
import mathbuild
def build_keep(ver):
    gen=mathbuild.generate
    def arrange(n,mods):
        s=gen(n,mods)
        a='n=drink_menu(s,buf,n);'
        assert s.count(a)==1
        return s.replace(a,'if s.x[POT]==FAIRY{buf[n]=0;buf[n+1]=83;return n+2}\n    '+a)
    mathbuild.generate=arrange
    try:mathbuild.build(ver,32)
    finally:mathbuild.generate=gen
def check(ver):
    f=real(23442);g=Game(f)
    u=read(J/'extension/e21b/dev/23442.gz')
    q=u['states'][5];s=tuple(map(int,q['state']))
    assert q['label']=='discard' and int(s[123])==70 and q['quote'][-1]['t']==2
    m=Machine(ver)
    assert m.menu(g,s)==[0,83]
    z=m.solve(g,s,2,3,500000,90000);assert z['act']==0
    assert q['quote'][-1]['answer']['lo']==z['lo']
    lab=Probe()
    z2=play(lab,m,prefix(23442),wider)
    cold(lab,m,prefix(23442),z2);lab.close();m.close()
    print(z['lo'],z2['loss'],[v['label']for v in z2['states']],now(),flush=True)
    store(f'vital/{ver}.gz',dict(tie=z,first=u['terminal'],other=z2))
if __name__=='__main__':
    if sys.argv[1]=='tie':
        if not (J/f'build/{sys.argv[2]}/meta.json').exists():build_keep(sys.argv[2])
        check(sys.argv[2])
    if sys.argv[1]=='prove':
        for k in BATCH21:
            f=real(k);w=width5(Game(f),2,0)
            assert w
            print(k,w,now(),flush=True)
            layer(k,f,0,2,'finite',196000000,'finite-penalty-128','fv'+str(w),5100000)
