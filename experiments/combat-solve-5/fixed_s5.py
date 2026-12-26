"""B1 adapter for ordered primitive item slots. The baseline driver is unchanged."""
from open_s5 import *
SECOND=158
TARGETED={2,25,26}
OLD_MENU=check.menu
OLD_PROJECT=check.project
def split(f):
    return len(f['board']['potions'])==2 and tuple(f['board']['potions'])not in wide1.old.PAIRS
class BoundGame(Extended):
    def __init__(self,f):
        if not split(f):return super().__init__(f)
        b=f['board'];first,second=b['potions']
        a,t=map(math5.POT_CODE.__getitem__,(first,second))
        assert all(k in set(range(1,12))|set(range(14,20))|{21,24,25,26} for k in (a,t))
        super().__init__(dict(f,board=dict(b,potions=[first])))
        assert self.x[26]==a and self.x[SECOND]==0
        self.x[SECOND]=t
        self.init=(*self.init[:3],*self.x)
        self.start=(*self.start[:3],*self.x)
    def label(self,a):
        if 94<=a<=97:return math5.SINGLE[self.x[SECOND]]+'#2:'+str(a-94)
        return super().label(a)
def project5(g,s,b):
    if not isinstance(g,BoundGame)or not s[3+SECOND]:return OLD_PROJECT(g,s,b)
    assert b['potions']==[math5.SINGLE[s[29]],math5.SINGLE[s[3+SECOND]]]
    return OLD_PROJECT(g,s,dict(b,potions=b['potions'][:1]))
def menu5(g,f):
    if not isinstance(g,BoundGame)or not split(f):return OLD_MENU(g,f)
    items=f['board']['potions'];positions=[];extra={}
    for idx,text in enumerate(f['detail']):
        if text.startswith(('DrinkPotion','DiscardPotion'))and 'potion_slot: 1'in text:
            if text.startswith('DiscardPotion'):a=91
            elif math5.POT_CODE[items[1]]in TARGETED:
                assert 'target: None'not in text
                j=int(re.findall(r'[0-9]+',text)[-1]);assert 0<=j<4
                a=94+j
            else:
                assert 'target: None'in text
                a=87
            assert a not in extra
            extra[a]=idx
        else:positions.append(idx)
    v=OLD_MENU(g,dict(f,detail=[f['detail'][i]for i in positions]))
    assert not extra.keys()&v.keys()
    return {a:positions[k]for a,k in v.items()}|extra
# Shared projection callbacks are installed in this worker only. Foreign
# game instances retain the legacy projection, including compressed pairs.
check.menu=menu5
check.project=project5
def fixed(f,u):
    a,g=inspect(f,u,'b1',BoundGame)
    b=f['board'];z=set(a['blocks'])
    if 'strength.intent'in z:z.remove('strength.intent')
    if split(f):
        codes=[math5.POT_CODE.get(t)for t in b['potions']]
        if all(c and c!=23 for c in codes):
            z.discard('pair.codec')
            if g is None and not z:z.add('binding.pair')
            if 'LiquidMemories'in b['potions']and 'Ashwater'in b['potions']:z.add('pending.free-exhaust')
    if g is None and not z:z.add('binding.unresolved')
    if not z and g.count[49]and u.call(g,'testforce',g.init)!=['1']:z.add('auto.resume')
    a.update(blocks=sorted(z),static=not z)
    return a,g
class New(Logged):
    def __init__(self,tag):
        self.ir=setup('prod');path=Z/'build'/tag
        binary=path/'service.exe'
        assert hashfile(binary)==read(path/'meta.json')['binary']
        self.p=subprocess.Popen([binary],stdin=-1,stdout=-1)
        self.width=163;self.legacy=False;self.events=[]

def verify0():
    b=read(Z/'lock-b0.json')
    assert b==read(D/'B0.json') and b['driver']==driver()
    assert b['library']==read(D4s/'LOCK.json')['library']
    for k,h in b['assets'].items():assert hashfile(Z/k)==h,k
    for k,h in b['sources'].items():assert hashfile(H/k)==h,k
    return hashfile(Z/'lock-b0.json')
def freeze5():
    import batch_s5
    h0=verify0()
    files=['build/try1/meta.json','build/try1/service.exe','controls-try1.gz','witness-try1.gz']
    for r in batch_s5.panel():
        if r['role']=='transfer':continue
        key='dev/try1/'+r['case']+'.gz';rec=read(Z/key)['V']
        assert 'full'in rec and 'error'not in rec
        files.append(key)
    witness=read(Z/'witness-try1.gz')
    for x,y in zip(read(Z/'witness-b0.gz'),witness,strict=True):
        assert 'failure'not in y and [v['next']for v in x['steps']]==[v['next']for v in y['steps']]
    src=Z/'build/try1';info=read(src/'meta.json')
    assert info['source']==libs()and info['binary']==hashfile(src/'service.exe')
    for n in ['meta.json','service.exe']:save('build/b1/'+n,(src/n).read_bytes())
    v=dict(at=now(),b0=h0,tier='L+',config=CONFIG,head=BASE,binary=info['binary'],library=libs(),driver=driver(),
        assets={k:hashfile(Z/k)for k in files},code={p.name:hashfile(p)for p in H.glob('*.py')},
        origin={str(p.relative_to(CR).as_posix()):hashfile(p)for p in [CC/'ironclad/fight_me.rs',CORE/'card_effects.rs',CORE/'potions.rs',CORE/'combat_loop.rs',CORE/'hooks.rs']})
    save('lock.json',v);save(D/'LOCK.json',v);print(v['at'],v['binary'])
def locked5(tag='b1'):
    assert tag=='b1';v=read(Z/'lock.json');auth4()
    assert verify0()==v['b0']and v==read(D/'LOCK.json')and v['config']==CONFIG
    assert libs()==v['library']and driver()==v['driver']
    assert hashfile(Z/'build/b1/service.exe')==v['binary']
    for root,field in [(H,'code'),(CR,'origin'),(Z,'assets')]:
        for k,h in v[field].items():assert hashfile(root/k)==h,k
    return v
if __name__=='__main__':freeze5()
