"""E58-v30/G1 unchanged. Trusted native Life observes public history and verifies each actually reached edge.
The historical admission is only for a signed domain. Live admission here is separate and conservative.
"""
from plan8 import *
import types
sys.path.insert(0,str(HERE.parent/'combat-tree-2-night'))
import fieldtest2 as ft
t=ft.context()
import match8 as m,scope8 as rules,admission8,wire8,life8,fixed_s5,layers8
from clocks8 import stamp,duration
from time import perf_counter_ns as ns
def inputs():
    p=ft.executable('v30')
    v=dict(tree=digest(p),g1=digest(ft.G1),solver=digest(t.Z/'build/end8/service.exe'),live=digest(t.Z/'observer/life.exe'))
    assert v['solver']==read(t.D/'DOMAIN.json')['binary'] and v['g1']==ft.G1HASH
    assert v['tree']==read(p.parents[1]/'closed.json')['private']['v30/full.exe'][1]
    assert v['live']==read(t.Z/'observer/life.json')['binary']
    return v
def live_gate(f,u):
    # No identity or pre-scored records. Restrict the S5 gate to simple openings,
    # recheck interactions against S8. Any uncertain shape goes to generic search before acting.
    b=f['board'];rel=set(dict(b['relics']));pots=b['potions'];cards={q['kind']for q in f['deck']}
    if not(0<b['hp']<=b['max_hp']<=120 and b['turn']==1 and b['phase']=='PlayerPlayPhase' and not b['choice']
        and not any(b[k]for k in ('top','bottom','play','discard','exhaust')) and 5<=len(b['hand'])<=8):return ['opening']
    if len(pots)>2 or list(range(len(pots)))!=b['potion_slots']:return ['belt']
    if rel&(rules.NEED|{'LizardTail','VexingPuzzlebox'})or set(pots)&(wire8.HEALTH|{'PowerPotion','AttackPotion','DistilledChaos'}):return ['memory/generation']
    if cards&{'Feed','StampedeCard','HellraiserCard','Havoc','Cascade','InfernalBlade','NotYet','ExpectAFight'}:return ['producer']
    if any(layers8.base_card(x)!=x for x in f['deck']):return ['layers']
    if len(f['deck'])>22 or len(b['enemies'])>3 or b['stars']:return ['size']
    if any(x['cost_modifiers']or x['replay']or x['level']>1 for x in f['deck']):return ['printing']
    # No Stampede here. Do not call S8 IPC on any older game state.
    stub=types.SimpleNamespace(ir=u.ir)
    oldp,oldm=rules.check.project,rules.check.menu
    try:
        rules.check.project=rules.wire6.OLD_PROJECT
        rules.check.menu=rules.wire6.OLD_MENU
        a,_=fixed_s5.fixed(f,stub)
    finally:
        rules.check.project,rules.check.menu=oldp,oldm
    h=rules.sha(rules.raw(f))
    meta=dict(pots=pots,extra=cards,rels=rel,foe=rules.math5.FOES.get(rules.math5.ids(b)),public=h,rank='live',entry='',donor='')
    if meta['foe']is None:return ['roster']
    if rules.prev.veto(meta):return ['top.extract']
    base=dict(seven=a['blocks'],key=rules.key(meta),public=h)
    # The excluded mechanisms are exactly those using the indexed lookup in the old predicate.
    gate=types.FunctionType(rules.gate_public.__code__,dict(vars(rules),layer_risks=lambda:{},restored=lambda _,x:x,sources=None))
    z=gate(meta,f,base)+admission8.additional(f)
    if z:return z
    g=m.Game8(f)
    if g.x[121] or g.init[124] or g.gen or g.pp:return ['finite/generated']
    if u.call(g,'identity',g.init)!=['combat-math/6/v0.113.0']:raise AssertionError('abi')
    m.compare8(g,g.init,u,f)
    return []
def decide(h,g,s,u,a,j):
    return ft.public_choice({'new':h},{'S':ft.limb(58)},g,s,u,a,j)
class E58:
    def __init__(self):
        self.assets=inputs()
        self.buf=ExitStack()
        self.u=self.buf.enter_context(t.worker8('end8'))
        self.h=self.buf.enter_context(ft.service('v30'))
        self.p=self.buf.enter_context(closing(life8.Life()))
    def close(self):self.buf.close()
    def quote(self,request,mode='fresh'):
        live=dict(request,init=True)
        start=ns();observer=self.p
        if mode=='fresh':
            try:
                # Keep one live observer session. Admission sees the very initial display only.
                frame,=self.p(**live,history=True)
                f=m.open_live(lambda **_: [dict(frame)],live)
                first=True
                def observer(**args):
                    nonlocal first
                    if first:
                        assert args==dict(live,history=True)
                        first=False
                        return [dict(frame)]
                    return self.p(**args)
                bars=live_gate(f,self.u)
            except Exception as e:
                fr=traceback.extract_tb(e.__traceback__)[-1]
                bars=[f'bind.{Path(fr.filename).stem}.{fr.lineno}.{type(e).__name__}']
            if bars:return dict(pass_to_native=bars,gate_ns=ns()-start)
        else:assert mode=='legacy'
        t0=ns()
        r=m.drive(observer,live,self.u,'S',lambda *x:decide(self.h,*x),keep=True)
        r.update(gate_ns=t0-start,e58_ns=ns()-t0)
        return r
def survey(label_name,n):
    order=cohort('dev',192)
    c=Counter()
    with closing(E58())as h:
        for k in ['1Normal','1Weak']:
            for j,p in enumerate(order[k][:n]):
                key=f'math/{label_name}/{k}/{j:04}.gz'
                if (OUT/key).exists():continue
                req,e=sample('dev',*p)
                r=h.quote(req)
                c[k,(r.get('pass_to_native')or['error'if 'error'in r else 'ok'])[0]]+=1
                if 'error'in r:info(k,j,'error',len(r['tape']),r['error'][-220:])
                save(key,orjson.dumps(dict(i=p,r=r)))
                if (j+1)%64==0:info(k,j+1,c[k,'ok'],c[k,'error'])
    info(c.most_common(16))
if __name__=='__main__':survey(sys.argv[1],int(sys.argv[2]))
