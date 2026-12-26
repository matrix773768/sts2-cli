"""Additional independent single-colorless templates. The 158 register
is live for one identity only. Never compose arbitrary templates."""
from whiteqa5 import *
from signal5 import strip
import math5,mathbuild,inspect,compare5,grantbuild5,packing5,reach5,floor5,genstudy5
EXTRA='ThrummingHatchet Bolas GoldAxe Rend DarkShackles PrepTime RollingBoulder TheBombCard PanicButton SecretTechnique SecretWeapon Anointed Restlessness'.split()
assert len(KINDS)==118
KINDS.extend(EXTRA)
PATCH=[
('    if g.enemy==122{s.x[SHELL]', '''    extra_end(g,&mut s);
    if s.won(){return Move::new(s)}
    if g.enemy==122{s.x[SHELL]'''),
('    t.x[WOUNDED]=t.x[WOUNDED].min(1);','''    extra_start(g,t);
    if t.won(){out.draw=0;return out}
    t.x[WOUNDED]=t.x[WOUNDED].min(1);'''),
('g.cards[k].kind==SLEEP).map','(g.cards[k].kind==SLEEP||g.cards[k].kind==RESTLESS||(matches!(g.cards[k].kind,AXE|ANOINTED)&&g.cards[k].up!=0))).map'),
('    if s.x[CHOICE]==UPGRADE_CHOICE{','''    if matches!(s.x[CHOICE],18|19){
        for j in 0..g.n{if count(s.b,j)>0&&matches_secret(g.cards[j],s.x[CHOICE]){buf[n]=65+j as u8;n+=1}}
        assert!(n>0);return n
    }
    if s.x[CHOICE]==UPGRADE_CHOICE{'''),
('81=>!matches!(s.x[CHOICE],0|9|10|12|13|14|15|16|17)','81=>!matches!(s.x[CHOICE],0|9|10|12|13|14|15|16|17|18|19)'),
('            65..=80 if s.x[CHOICE]==17=>{','''            65..=80 if matches!(s.x[CHOICE],18|19)=>{
                let j=(a-65)as usize;
                count(s.b,j)>0&&if s.x[CHOICE]==19{g.cards[j].hit>0}else{skill(g.cards[j])}
            },
            65..=80 if s.x[CHOICE]==17=>{'''),
('        if z.x[CHOICE]==UPGRADE_CHOICE{forge_one','''        if matches!(z.x[CHOICE],18|19){
            let card=z.x[WAIT]as usize-1;
            take(&mut z.b,k);add(&mut z.h,k);z.x[CHOICE]=0;z.x[WAIT]=0;
            if g.cards[card].up==0{z.x[USED]=1}else{add(&mut z.r,card)}
            return o
        }
        if z.x[CHOICE]==UPGRADE_CHOICE{forge_one'''),
('    let times=if id==15','''    let shield=if s.x[AUX]>0&&study_extra(g).is_some_and(|q|q.1.kind==PANIC){0}else{shield};
    if study_extra(g).is_some_and(|q|q.1.kind==AXE){z.x[AUX]+=1}
    let times=if id==15'''),
('        if id==48{raw+=','''        if id==AXE{raw=raw-1+s.x[AUX]as u16}
        if id==REND{raw=raw-1+10+2*c.up as u16+(5+3*c.up as u16)*((s.x[loc(VUL,j)]!=0)as u16+(s.x[loc(WEAK,j)]!=0)as u16)}
        if id==48{raw+='''),
('        SLAM|FLAME|HOWL|MANGLE|PACT|TEAR=>(),','''        HATCHET|BOLAS=>z.x[AUX]=1,
        AXE|REND=>(),
        SHACKLE=>{
            if g.enemy==0&&z.x[GATE]>0{z.x[GATE]-=1}else{z.x[DRAIN+j]+=9+6*c.up}
            exhaust=true
        },
        PREP=>{z.x[AUX]+=4+2*c.up;return o},
        BOULDER=>{z.x[AUX]+=5+5*c.up;return o},
        BOMB=>{assert_eq!(z.x[AUX]&4,0);z.x[AUX]|=4},
        PANIC=>{z.x[AUX]=2;exhaust=true},
        SECRET_SKILL|SECRET_ATTACK=>{tutor(g,z,k,id);exhaust=c.up==0&&z.x[CHOICE]==0},
        ANOINTED=>exhaust=true,
        RESTLESS=>if z.h==0{z.x[E]+=2+c.up;o.draw=2+c.up},
        SLAM|FLAME|HOWL|MANGLE|PACT|TEAR=>(),''')]
def build(tag,width,pack):
    orig=mathbuild.generate
    def gen(n,mods):
        out=orig(n,mods)
        for a,b in PATCH+grantbuild5.PATCHES:
            assert out.count(a)==(2 if a.endswith('==UPGRADE_CHOICE{')else 1),(a,out.count(a))
            out=out.replace(a,b,1)
        return out+(HOME/'extra5.rs').read_text('utf8')
    mathbuild.generate=gen
    try:
        if pack:packing5.pack_build(tag,width)
        else:mathbuild.build(tag,width)
    finally:mathbuild.generate=orig
class Model(Game):
    def __init__(self,f):
        super().__init__(f)
        ext=[k for k,u in self.tags if k>=118]
        if ext:
            assert len(ext)==1 and self.count[ext[0]]==1
            assert set(self.count)<={0,1,2,3,7,ext[0]} and self.enemy in (0,4,7,100,105)
            assert not f['board']['potions']and not f['board']['powers']
    def units(self,t,s=None):
        a,b,c=super().units(t,s)
        if self.count[130]:a+=2;c=math.lcm(c,unit(self.n,3))
        return a,b,c
def adapt():
    v=math5.val
    def spec(c):
        q=v(c)
        if q[0] in (120,121):return (*q[:3],1,*q[4:])
        return q
    math5.val=spec
    for mod in (math5,compare5,reach5,floor5,choose5):mod.Game=Model
    code=inspect.getsource(compare5.project).replace('16,17))','16,17,18,19))').replace(
        "p['ManglePower']=x[128+j]","p['DarkShackles'if g.count[122]else 'ManglePower']=x[128+j]").replace(
        "    assert without_zero(powers)==dict(b['powers'])",'''    for i,k in [(123,'PrepTime'),(124,'RollingBoulder'),(126,'NoBlock')]:
        if g.count[i]:powers[k]=x[158]
    if g.count[125]:
        assert sorted(n for k,n in b['powers']if k=='TheBomb')==[j+1 for j in range(3)if x[158]&(1<<j)]
        if 'TheBomb'in dict(b['powers']):powers['TheBomb']=dict(b['powers'])['TheBomb']
    assert without_zero(powers)==dict(b['powers'])''')
    exec(code,vars(compare5))
if __name__=='__main__':
    if sys.argv[1]=='build':build(sys.argv[2],int(sys.argv[3]),False)
    if sys.argv[1]=='test':
        import whiteqa5
        adapt()
        whiteqa5.WHITE=EXTRA
        whiteqa5.check(sys.argv[2],sys.argv[3],int(sys.argv[4]))
