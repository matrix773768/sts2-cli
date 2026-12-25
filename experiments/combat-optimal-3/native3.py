from rules3 import *
import random
class Lab:
    def __init__(self):
        self.p=subprocess.Popen([native(),'lab'],stdin=-1,stdout=-1)
    def __call__(self,**kw):
        self.p.stdin.write(raw(kw)+b'\n');self.p.stdin.flush()
        return orjson.loads(self.p.stdout.readline())
    def start(self,s):return self(seed=s,init=True)[0]
    def close(self):
        self.p.stdin.close()
        assert self.p.wait()==0
NAMES2=['StrikeIronclad','DefendIronclad','Bash','AscendersBane']
def kind(c):
    assert not c['level'];return (NAMES2+CARDS).index(c['kind'])
def counts(cards,bag=False):
    v=[0]*10
    for c,n in (cards if bag else ((x,1)for x in cards)):v[kind(c)]+=n
    return tuple(v)
def origin(i,a,f):
    b=f['board']
    assert f['enc']==[IDS[i],'Normal'if i==7 else'Weak',0],f['enc']
    assert b['hp']==64 and b['max_hp']==80 and b['relics']==[['BurningBlood',None]] and not b['potions'] and counts(f['deck'])==deck(a)
    assert counts(b['discard'])==counts(b['exhaust'])==Z
    es=b['enemies']
    g=state(i,[v['hp']for v in es],['MultiAttack','Attack','Debuff'].index(es[0]['intent'])if i==6 else 0)
    assert g in roots(i),g
    return g
