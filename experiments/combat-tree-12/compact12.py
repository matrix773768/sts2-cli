"""Lossless compact binding. Oversize inputs remain real roots of the tree."""
import env12
from tree11 import *
from env12 import *
import tree11 as base
import domain11 as old
api=inputs()
RULEDIR=OUT/'queue1'
def once(src,a,b):
    assert src.count(a)==1,a
    return src.replace(a,b)
def make_binding():
    import inspect
    src=inspect.getsource(old.admit)
    src=once(src,'extra=cards,',"extra=[c['kind'] for c in f['deck']],")
    src=once(src,'len(f[\'deck\'])>22','len(f[\'deck\'])>40')
    src=once(src,"    if set(pots)&{'PowerPotion','AttackPotion'} or 'InfernalBlade' in cards:return ['pool'],None",'')
    src=once(src,"    if g.gen or g.pp:return ['pool'],None",'')
    src=once(src,"        rawblocks.discard('projection.198')","        rawblocks-= {'projection.166','projection.198'}")
    src=once(src,"    rawblocks=blocks(f,u)","""    rawblocks=blocks(f,u)
    wire=oldmath.wire8
    if foe in wire.MIX.values() or foe==wire.swarm8.SWARM:
        rawblocks.discard('projection.198')
    if ('BoomingConch'in rel and b['energy']==4 and b['max_energy']==3
        and len(b['hand'])==7 and b['phase']=='PlayerPlayPhase' and not b['choice']
        and Counter(map(rules.displays,rules.math5.keys(b)))==Counter(map(rules.displays,f['deck']))):
        rawblocks-={'resources','zones'}
    if len(pots)==2 and all(x in rules.math5.POT_CODE for x in pots):
        rawblocks.discard('binding.pair')""")
    # The newer boss decoder verifies all powers, HP, intent, block and attack.
    ctx=dict(vars(old))
    exec(compile(src,'<compact12>','exec'),ctx)
    return types.FunctionType(old.opening.__code__,ctx)
opening=make_binding()
@lru_cache(maxsize=1)
def install():
    bundle()
    if RULEDIR.joinpath('pin.json').is_file():
        meta=read(RULEDIR/'pin.json')
        assert all(digest(RULEDIR/k)==v for k,v in meta['files'].items())
        base.bundle=lambda:RULEDIR
    original=w.project8
    def view(g,s,b):
        if g.enemy in hardships.BOSSES.values():
            enemies=[]
            for j,e in enumerate(b['enemies']):
                if not e['hp']:
                    enemies.append(e)
                    continue
                p=dict(e['powers'])
                if g.enemy!=206:assert p.pop('Demise',0)==s[194+j]
                shack=p.pop('ShacklingPotion',0)
                assert shack==7*((s[304]>>j)&1)
                if shack:p['ManglePower']=p.get('ManglePower',0)+shack
                enemies.append(dict(e,powers=list(p.items())))
            b=dict(b,enemies=enemies)
        return original(g,s,b)
    w.project8=w.check.project=w.wire7.project7=view
class Compact(Tree):
    def __init__(self):
        install()
        super().__init__()
    play=types.FunctionType(Tree.play.__code__,dict(vars(base),opening=opening))
def scan(scope):
    group=api.cohort('dev',192)
    result=[]
    with closing(Compact()) as lab:
        for cell in CELLS[:4]:
            count=Counter();added=Counter()
            for j,pair in enumerate(group[cell][:scope]):
                if j%40==0:guard()
                req,_=oldmath.sample('dev',*pair)
                frame,=lab.p(**req,init=True,history=True)
                bars,g=opening(frame,lab.u)
                oldlog=prev.OUT/f'dev/expanded/{cell}-{j}.gz'
                prevbar=read(oldlog)['bars'] if oldlog.exists() else ['-']
                b=frame['board']
                result.append([cell,j,rules.math5.ids(b),bars,prevbar,tags(frame,g),bool(g and g.x[121])])
                count.update([bars[0] if bars else 'ok'])
                if not bars and prevbar:added[prevbar[0]]+=1
            info(cell,count.most_common(9),added.most_common(8))
    info('scan',save(f'dev/scan{scope}.gz',orjson.dumps(result)))
if __name__=='__main__':scan(int(sys.argv[1]))
