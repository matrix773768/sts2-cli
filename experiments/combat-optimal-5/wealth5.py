"""Gold-dependent attack and bounded power interactions. No other gold
sources/sinks; 0.113.0 only. Keep a single copy on a D0 starting deck."""
from jointlast5 import *
import jointlast5 as prev,extrareg5
assert len(KINDS)==138
KINDS.append('MyShinies')
choices={'MyShinies','PanacheCard','NostalgiaCard'}
class Gold(Last):
    def __init__(self,f):
        if f.get('triple')or any(v['kind']=='MyShinies'for v in f['deck']):
            Game.__init__(self,f)
            assert self.enemy in (0,4,7,100,105)and not f['board']['powers'] and not f['board']['potions']
            cards=[KINDS[k]for k in self.count if k>3]
            assert len(set(cards)&choices)==1 and len(cards)==self.n-11
            assert len(cards)==1 or (len(cards)==2 and self.enemy==105 and len(set(cards)&attacks)==1)
            assert set(dict(f['board']['relics']))<={'BurningBlood','PhialHolster'}
            if self.count[138]:
                lvl=next(u for k,u in self.tags if k==138)
                hits=f['board']['gold']//(10 if lvl else 20)
                assert 0<=hits<=60
                self.x[158]=hits
                self.start=(*self.start[:3],*self.x)
                self.init=(*self.init[:3],*self.x)
        else:super().__init__(f)
def setup():
    enable()
    for mod in (math5,compare5,reach5,floor5,choose5,pactqa5,a,w,line5):mod.Game=Gold
    a.WHITE=w.WHITE=sorted(choices)
    a.A0=w.A0=attacks
    a.C0=w.C0=choices
def build_gold():
    def gen(n,modules):
        d=J/'build/ly2';assert hashfile(d/'math.rs')==read(d/'meta.json')['src']
        src=(d/'math.rs').read_text('utf8')
        for a,b in [('let hits=if id==FIEND','let hits=if id==138{s.x[READY]}else if id==FIEND'),('OMNI=>(),','OMNI|138=>(),')]:
            assert src.count(a)==1
            src=src.replace(a,b)
        for a,b in [
          ('29=>exhaust=true,','29=>{exhaust=true;if unit_card(g,MEMORY_TOP){z.x[COUNTED]=1}},'),
          ('    else{redirect(g,z,k)}','''    else{redirect(g,z,k)}
    // First call is the power itself, which already returned. On this
    // domain subsequent plays have no pending prompts or asynchronous draws.
    if s.x[READY]!=0&&unit_card(g,PANACHE){
        z.x[COUNTED]+=1;
        if z.x[COUNTED]==5{
            z.x[COUNTED]=0;
            for target in 0..4{
                if z.x[loc(HP,target)]!=0{z.hit(target,s.x[READY])}
            }
        }
    }''')]:
            assert src.count(a)==1
            src=src.replace(a,b)
        return src
    mathbuild.generate=gen
    mathbuild.build('coinB',16)
def controls():
    setup()
    extrareg5.EXTRA=['MyShinies','NostalgiaCard','PanacheCard','Purity']
    exercise('coinB','coinRB',extrareg5.inputs(24,192000))
def adapt5():
    env=vars(prev).copy()
    env.update(Cross=Gold,activate=setup,neutrals=choices)
    for fn in [prev.check,prev.plan,prev.go]:
        src=inspect.getsource(fn).replace('ly2','coinB').replace('finalcross','coincross').replace('jointlast5.py','wealth5.py').replace('lst2','coinRB').replace('2600','2490')
        exec(src,env)
    return env
if __name__=='__main__':
    op=sys.argv[1]
    if op=='build':build_gold()
    if op=='controls':controls()
    if op=='test':adapt5()['check'](sys.argv[2],*map(int,sys.argv[3:]))
    if op=='plan':adapt5()['plan'](sys.argv[2])
    if op=='go':adapt5()['go'](*map(int,sys.argv[2:]))
