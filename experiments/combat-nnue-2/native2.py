"""Frozen FULL admission and physical replay. Keep all first passes and any timing repeats."""
from bridge2 import *
from contextlib import contextmanager
CONFIG=dict(m='mu',G='G',K='G4',H='wide',T='T1')
ARMS='PrmGKHT'
def use(label):
    t=base()
    t.c.OUT=t.b.OUT=OUT
    t.c.DOC=t.b.DOC=DOC
    # Accessors for the sealed ancestors are deliberately left in their own namespaces.
    if label.startswith('nativeS'):
        return t,'r2','S',[x['rank'] for x in get('dev.gz')['groups']['S'][:2]]
    plan=get('plan.json')
    return t,plan['L']['build'],plan['L']['weights']['G'],plan['native']
def pick(h,g,s,u,a,index):
    if a=='r':
        from roll8 import quote
        return quote(g,s,u,a,index)
    at=now()
    assert g.x[121]==s[124]==0
    reply=send(h,'again' if index else 'act',dict(code=g.code,state=s),CONFIG[a],12,24)
    d,=reply['D']
    q=unpack(d)
    return dict(q,path=path(q),ns=now()-at),[]
def execute(label):
    guard()
    t,build,student,ids=use(label)
    def log(name,group,arms):
        assert name==label and arms==ARMS
        rows=t.get(ids)
        assert len(set(t.donor(r) for r in rows))==len(rows)
        assert not t.owners().intersection(t.donor(r) for r in rows)
        data=dict(sample=t.info(rows),arms=arms,config=CONFIG,group=group,
            exe=pin(executable(build)),model=pin(model(student)),code=pin(HOME/'native2.py'),
            rule=t.read(t.D/'DOMAIN.json')['binary'],prior=pin(OUT/'schedule.json'))
        save(label+'/lock.json',data)
        return rows
    t.b.pin=log
    t.b.engine=lambda:service(build,student)
    t.b.method=lambda h:lambda *v:pick(h,*v)
    t.b.paired(label,'pilot' if label.startswith('nativeS') else 'transfer',ARMS)
if __name__=='__main__':execute(sys.argv[1])
