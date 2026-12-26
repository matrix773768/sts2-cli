"""Receding suffix. Order by exact short cost, but allow a later price for
guaranteed closure. External full-policy reader scores every accepted policy."""
from rescue5 import *
import rescue5 as base,inspect
DST=J/'rolling'
def build():
    def gen(n,modules):
        d=J/'build/us16';assert hashfile(d/'math.rs')==read(d/'meta.json')['src']
        src=(d/'math.rs').read_text('utf8')
        # floor(h) equality only while h>2. Beyond, consult min(t,2) to
        # order, retaining all legal actions including paying cards.
        for a,b in [('let h=t.saturating_sub(self.gap);','let h=t.saturating_sub(self.gap);let h=if h<=2{0}else{h};'),
                    ('self.floor.quote(m,1,r)?','self.floor.quote(m,t.min(2),r)?'),
                    ('if m.cost!=0&&!m.turn{continue}','// Ranking only.'),
                    ('16=>3300000','16=>4250000')]:
            assert src.count(a)==1,a
            src=src.replace(a,b)
        return src
    mathbuild.generate=gen
    mathbuild.build('roll16',16)
def work(k,t,h=None):
    [r]=[x for x in csv.DictReader((DOC/'REAL-BOUNDS.csv').open())if x['rank']==str(k)]
    assert r['domain']=='dev'and r['contract']=='fixed'
    z=evidence5.norm(J/r['lo_source']);f=real(k)
    assert z['root']==sha(raw(f))and not z['open']and z['lo']==r['lower']
    h=h or z['depth']
    assert width5(Game(f),t,0)in (8,16) and t>h
    x=dict(k=k,h=h,depth=t,lower=z['lo'],source=z['source'],version=z['version'],prior_ms=z['floor_ms'],frame=z['root'])
    while ram()[1]<11200000000 and left()>3240:time.sleep(8)
    if left()<3240:return
    safe(10e9)
    env=vars(base).copy()
    env['FOLDER']=DST/f'{h}-{t}'
    src=inspect.getsource(base.trial).replace('18800000,870000','279000000,4250000').replace('1480000','2010000')
    exec(src,env)
    q=env['trial'](x,'roll16')
    if q['status']in ('interval','equal'):
        from replay5 import replay
        print(r['upper'],q['audit']['value'],now(),flush=True)
        replay(env['FOLDER']/str(k)/'roll16/result.json')
def report():
    rows=[]
    for p in sorted(DST.glob('*/*/*/result.json')):
        q=read(p);case=q['case'];k=case['k']
        [r]=[x for x in csv.DictReader((DOC/'REAL-BOUNDS.csv').open())if x['rank']==str(k)]
        a=q.get('audit',{});v=a.get('value')
        old=r['upper']
        improved=v and (not old or F(v)<F(old))
        loss=None
        if v:
            assert hashfile(p.parent/'policy.txt')==q['policy']and F(v)>=F(r['lower'])
            z=read(p.parent/'native.gz')
            assert z['run']==z['again']
            loss=z['run']['loss']
        rows.append(dict(k=k,h=case['h'],t=case['depth'],lower=r['lower'],prior=old,new=v,status=q['status'],improved=int(bool(improved)),
                   nodes=q['boolean'].get('nodes'),price_ms=a.get('cpu',0)/1e6,states=a.get('states'),cpu_ms=q['cpu']/1e6,peak=q['peak'],native=loss))
    sheet('ROLLING',rows)
    print(len(rows),sum(y['improved']for y in rows),now())
if __name__=='__main__':
    if sys.argv[1]=='go':work(*map(int,sys.argv[2:]))
    if sys.argv[1]=='build':build()
    if sys.argv[1]=='report':report()
