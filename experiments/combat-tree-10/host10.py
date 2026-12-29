"""Single online controller, capability dispatch at the initial public display.
The native domain uses C menus and a paired outcome table. Absolutely no lookup
of historical actions or evaluation slot identifiers in the decision path.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build10 import binary
from local10 import *
import panel9 as p
from arena9 import proof as pv,math8,hdr
from plan8 import cohort
pv.ac.OUT=pv.h.OUT=OUT
def short(menu,values,req):
    assert len(menu)==len(values)==req['count'] and all(math.isfinite(float(x))for x in values)
    j=req['agreed']
    def key(e):
        return (e['hp'],e.get('block'),e.get('energy'),tuple(e.get('potions',[])),
            tuple(map(tuple,e.get('powers',[]))),tuple((x['hp'],x.get('block'),tuple(map(tuple,x.get('powers',[])))) for x in e.get('enemies',[])))
    used=set() if j==None else {key(menu[j]['end'])}
    result=[]
    for i in sorted(range(len(menu)),key=lambda i:-values[i]):
        e=menu[i]['end']
        if e.get('terminal'):continue
        k=key(e)
        if k in used:continue
        used.add(k)
        result.append([i,0. if j==None else float(max(-14,min(14,values[i]-values[j])))])
        if len(result)>=req['width']:break
    return result
def install():
    import poextra
    respond=poextra.Quotes.respond
    def exchange(self,q):
        if 'look10' in q.get('por_keys',{}):
            assert self.offer is None and self.planned is not None
            _,menu,values=self.planned
            return short(menu,values,q['por_keys']['look10'])
        return respond(self,q)
    poextra.Quotes.respond=exchange
def setting(**kw):
    return dict(dict(pilot=5,samples=14,width=4,extra=3,cap=112,win=30.,z=.5,margin=1.35,
         extra_cost=1.8,prior=.75,screen=True,salt=77801387),**kw)
def default():
    return dict(cap=192,look=setting())
class Unsupported(Exception):
    """Stop at the first failed live edge. Never change controllers after entry."""
class Host(pv.Verify):
    def __init__(self,tag,math=True):
        if tag=='original':
            super().__init__()
        else:
            self.buf=ExitStack()
            t=pv.ac.base()
            c,bb,cs,b=t.b.packages()
            contract=t.read(t.Z/'contracts.json')
            assert cs==contract['configs'] and b==contract['bin'] and digest(c.U/'build.json')==contract['build']
            assert all(digest(ROOT/n)==h for n,h in contract['host'].items())
            assert t.b.check_sources()==t.read(t.Z/'verified-base.json')
            c.K=c.DL=bb.K=OUT
            d=OUT/f'hosts/research-{os.getpid()}-{time.time_ns()}'
            c.prep(d,binary(tag),dict(adapter='tree10',tag=tag))
            c.boot(d,mask=0)
            self.c,self.cfg,self.dir=c,cs[0],d
            self.probe=self.buf.enter_context(closing(pv.g.Probe('g3')))
            self.nv=c.lab.live.nv
            self.lab=self.nv.LAB
            self.buf.callback(self.lab.close)
            install()
        self.math=self.buf.enter_context(closing(math8.E58())) if math else None
    def native(self,b,cfg):
        live=self.c.lab.live
        live.paired.select(live.W)
        self.c.lab.pc=cfg
        self.lab.co=self.c.eng.poidentity.hard(cfg,live.TAG)
        self.lab.extract={};self.lab.arm='L';self.lab.od_inputs=[];self.lab.od_cost=0
        j=self.nv.fight_job(b['seed'],b['prefix'],b['expected'])|dict(act=b['act'])
        q=dict(j,task='A',outer_query=dict(tp8_natural=True,prefix=b['prefix']),por_entry=True,act2_run=True,
          act2_chance=True,record=True,extended=True,audit_root_public=True,ov_record=True)
        del q['prefix']
        w,r=self.lab.run(q,'B2-NBC')
        self.c.eng.poidentity.check(w,cfg)
        assert not r['invalid'] and w['steps']==len(w['tape']) and w['world']==b['seed']
        assert w['audit_root_public']['board']['hp']==b['entry'] and w['audit_root_public']['deck']==b['public']['deck']
        ent,=w['ov_fights']
        assert ent['entry']==b['public'] and ent['step']==0
        assert w['status'] in ('BattleVictory','Boss1Clear','Boss2Clear','Death')
        f,=w['settled']
        assert [x[1]for x in f['actions']]==w['tape'] and f['entry_step']==0
        assert all(f[k]==b[k]for k in ('floor','enc','room','boss','entry')) and f['before']==b['expected']['before']
        data=[]
        for z in w['search_log']:
            j=z['step'];entry=z.get('look10',{})
            assert ('look10' in z)==('look' in cfg)
            if 'grid'in entry:
                k=entry['best'];path=entry['options'][k][0]
                assert path==w['tape'][j:j+len(path)]
                for path,_,ix in entry['options']:
                    if ix>=0:assert z['options'][ix]['actions']==path
            data.append([j,z['turn'],z['stats']['steps'],z['count'],entry])
        return dict(tape=w['tape'],settled=f['hp'],won=w['status']!='Death',log=data,backend='native')
    def play(self,r,settings):
        start=time.perf_counter_ns()
        gate=['incompatible-interaction']
        scope=settings.get('scope','live')
        ordinary=r['prefix']['act']==1 and r['frame']['enc'][1] in ('Weak','Normal')
        if scope=='original' and not ordinary:
            gate=['outside-v30-validated-domain']
        elif self.math and not pv.h.protected(r):
            m=self.math.quote(hdr(r['prefix']))
            gate=m.get('pass_to_native')
            if not gate:
                if 'error' in m or m['off'] or not m['quotes']:
                    raise Unsupported(m)
                x=dict(math=m,tape=m['tape'],settled=m['settled'],won=not m['death'],backend='v30')
        if gate:
            x=self.native(r['prefix'],dict(self.cfg,**settings))
            x['bars']=gate
        x.update(arm='T',whole=time.perf_counter_ns()-start)
        self.independent(r,x)
        assert x['proof'] and x['won']==(x['settled']>0) and x['settled']>=0
        return x
def pilot(tag,label,n,extra=None):
    dev=cohort('dev',192);cfg=default() if extra is None else extra
    with closing(Host(tag))as v:
        for j in range(n):
            for cell in ('2Boss','1Elite','1Boss','2Elite','1Normal','2Normal','1Weak','2Weak'):
                k=f'dev/{label}/{cell}-{j}.gz'
                if (OUT/k).exists():continue
                guard()
                r=p.development(v,dev[cell][j])
                x=v.play(r,cfg)
                sc=get(f'scout/{cell}-{j}.gz')
                assert sc['public']==r['public']
                if 'look' not in cfg and x['backend']=='native':
                    assert x['tape']==sc['tape'] and x['settled']==sc['settled']
                if j<2:info(cell,j,sc['settled'],x['settled'],x['backend'],round(x['whole']/1e6))
                save(k,orjson.dumps(dict(result=x,cfg=cfg,tag=tag,public=r['public'],diff=x['settled']-sc['settled'])))
            info('row',j,guard())
if __name__=='__main__':pilot(*sys.argv[1:3],int(sys.argv[3]),{} if len(sys.argv)>4 else None)
