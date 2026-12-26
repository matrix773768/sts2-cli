"""Final restricted mechanisms. All per-turn shortcuts require the exact
D0 composition with only one added template, no potions or other triggers."""
from extra5 import *
import line5,whiteqa5
LAST='Omnislice Volley ThinkingAhead PanacheCard Automation Purity NostalgiaCard'.split()
assert len(KINDS)==131
KINDS.extend(LAST)
CHANGES=[
('    t.x[WOUNDED]=t.x[WOUNDED].min(1);','    follow_turn(g,t);t.x[WOUNDED]=t.x[WOUNDED].min(1);'),
('g.cards[k].kind==SLEEP).map','matches!(g.cards[k].kind,SLEEP|PURITY)).map'),
('ASH_CHOICE|THROW|CHOOSE_FUEL','ASH_CHOICE|THROW|CHOOSE_FUEL|20|21'),
('CLEANSE|THROW|FORESEE|CHOOSE_FUEL','CLEANSE|THROW|FORESEE|CHOOSE_FUEL|20'),
('81=>!matches!(s.x[CHOICE],0|9|10|12|13|14|15|16|17)','81=>!matches!(s.x[CHOICE],0|9|10|12|13|14|15|16|17|20)'),
('if matches!(s.x[CHOICE],11|13|16){s.h}', 'if matches!(s.x[CHOICE],11|13|16|20|21){s.h}'),
('if act==81{z.x[CHOICE]=0;', 'if act==81{if z.x[CHOICE]==21{z.x[WAIT]=0} z.x[CHOICE]=0;'),
('        if z.x[CHOICE]==UPGRADE_CHOICE{forge_one','''        if z.x[CHOICE]==20{
            let old=z.x[WAIT]as usize-1;
            take(&mut z.h,k);add(&mut z.b,k);push_top(z,k);
            if g.cards[old].up!=0{add(&mut z.r,old)}else{z.x[USED]=1}
            z.x[WAIT]=0;z.x[CHOICE]=0;return o
        }
        if z.x[CHOICE]==21{
            take(&mut z.h,k);z.x[WAIT]-=1;
            if z.h==0||z.x[WAIT]==0{z.x[CHOICE]=0;z.x[WAIT]=0}
            return o
        }
        if z.x[CHOICE]==UPGRADE_CHOICE{forge_one'''),
('if matches!(c.kind,WIND|CASCADE){return s.x[E]}','if matches!(c.kind,WIND|CASCADE|VOLLEY){return s.x[E]}'),
('    if id==HAVOC||id==SWORD{','''    if id==VOLLEY{
        if s.x[E]==0{add(&mut z.r,k);return o}
        z.x[READY]=s.x[E];z.x[FORK]=SWORD;o.draw=1;o.after=k;return o
    }
    if id==HAVOC||id==SWORD{'''),
('    let hits=3+c.up;', '    let hits=if c.kind==VOLLEY{std::mem::take(&mut s.x[READY])}else{3+c.up};'),
('                z.hit(target,hit);','''                let through=hit;
                z.hit(target,hit);
                if id==OMNI{o.cost+=splash(z,j,through,g.enemy)}'''),
('        SLAM|FLAME|HOWL|MANGLE|PACT|TEAR=>(),','''        OMNI=>(),
        THINK=>{z.x[WAIT]=k as u8+1;z.x[CHOICE]=20;o.draw=2;return o},
        // Three energy and no extra draw. Panache cannot reach five plays.
        PANACHE=>{z.x[READY]=10+4*c.up;return o},
        ROBOT|MEMORY_TOP=>{z.x[READY]=1;return o},
        PURITY=>{
            z.x[USED]=1;
            if z.h>0{z.x[CHOICE]=21;z.x[WAIT]=3+2*c.up}
            return o
        },
        SLAM|FLAME|HOWL|MANGLE|PACT|TEAR=>(),'''),
('    else{add(&mut z.r,k)}\n    o\n}', '    else{redirect(g,z,k)}\n    o\n}')]
def build(ver,n):
    def body(w,modules):
        f=J/f'build/cp{w}'
        assert hashfile(f/'math.rs')==read(f/'meta.json')['src']
        code=(f/'math.rs').read_text('utf8')
        for a,b in CHANGES:
            assert code.count(a)==1,(a,code.count(a))
            code=code.replace(a,b)
        return code+(HOME/'last5.rs').read_text('utf8')
    mathbuild.generate=body
    mathbuild.build(ver,n)
class Last(Game):
    def __init__(self,f):
        super().__init__(f)
        more=[k for k in self.count if k>=131]
        if more:
            assert len(more)==1 and self.count[more[0]]==1 and self.n==12
            assert set(self.count)=={0,1,2,3,more[0]}and self.enemy in (0,4,7,100,105)
            assert not f['board']['potions'] and not f['board']['powers']
            assert set(dict(f['board']['relics']))<={'BurningBlood','PhialHolster'}
    def units(self,t,s=None):
        r,b,c=super().units(t,s)
        if self.count[132]:r+=1;c=math.lcm(c,6**3)
        if self.count[133]:r+=1;c=math.lcm(c,unit(self.n,2))
        return r,b,c
def enable():
    for mod in (line5,compare5,math5,floor5,reach5,choose5):mod.Game=Last
    src=inspect.getsource(compare5.project).replace('16,17))','16,17,20))').replace('x[24]==11','x[24]in (11,21)').replace('    assert without_zero(powers)==dict(b[\'powers\'])',"""    for i,nm in [(134,'Panache'),(135,'Automation'),(137,'Nostalgia')]:
        if g.count[i]:powers[nm]=x[158] if i==134 else int(x[158]>0)
    assert without_zero(powers)==dict(b['powers'])""")
    exec(src,vars(compare5))
    src=inspect.getsource(compare5.audit_edge).replace('g.count[43] and any','(g.count[43]or g.count[132]) and any')
    exec(src,vars(compare5))
    line5.audit_edge=compare5.audit_edge
def regression(tag,n,offset):
    import extrareg5
    extrareg5.EXTRA=LAST
    exercise('ls'+tag,'lst'+tag,extrareg5.inputs(n,offset))
if __name__=='__main__':
    op=sys.argv[1]
    if op=='build':build(sys.argv[2],int(sys.argv[3]))
    elif op=='test':
        enable();regression(sys.argv[2],int(sys.argv[3]),int(sys.argv[4]))
