"""Cold single stream. No policy solve. Compare compact edges to independent wide support and native outcomes."""
from freeze3 import *
def check_x(p,u,inp,x,cfg):
    seq,data=replay2.physical(p,inp,x)
    assert sha(raw(seq))==x['fingerprint']
    delta=[v-b for b,v in zip(x['before'],x['after'],strict=True)]
    assert min(delta)>=0 and sum(delta[1:4])==x['cpu'] and delta[0]==x['wall']and delta[4]==x['physical']
    row=x['row'];check.history(seq[0],inp);g=Game(seq[0]);g.maxhp=seq[0]['board']['max_hp']
    assert row['key']==g.code and row['mask']==sum(g.count[k]*v for k,v in [(7,4),(8,16),(10,8),(12,2),(28,1)])
    g.slots=[LANES.index(k)for k,_ in g.tags];g.mask=row['mask']
    parts=iter(row['parts']);pending=[];s=g.init;cnt=Counter();hp=64;digests=[]
    for i,(f,nf,edge)in enumerate(zip(seq[:-1],seq[1:],row['edges'],strict=True)):
        assert hp==f['board']['hp']
        if not pending:
            part=next(parts);tries=part['tries'];goal=cfg['depthB'if g.count[10]else 'depthR'][ORDER.index(g.enemy)]
            assert part['at']==i and part['hp']==hp and raw(pack(g,s))==raw(part['root'])
            assert [a['t']for a in tries]==list(range(goal,goal-len(tries),-1))
            assert all(q['work']==cfg['work']and q['ns']>=0 for q in tries)and all(not a['path']for a in tries[:-1])
            q=tries[-1];pending=list(q['path']);assert pending and q['visits']<=q['work']
            cnt.update(quotes=len(tries),retries=len(tries)-1,completed=1,depth=q['t'])
        menu=check.compare(g,s,u.large,f);a=edge['act']
        assert menu[a]==nf['index']and edge['public']==sha(raw(f))
        label=g.label(a);name,_,target=label.partition(':')
        code={'StrikeIronclad':1,'DefendIronclad':5,'Bash':3,'end':6,'RageCard':7,'TwinStrike':9,'ShrugItOff':13,'Bloodletting':14,'Inflame':15}[name]+int(target or 0)
        assert code==pending.pop(0)==edge['code']
        k,cost,n,dig=diff(u,g,s,hp,a);digests.append(dig)
        y,paid,w,d=check.audit_edge(g,s,a,u.large,hp,nf)
        assert 0<w<=d and [w,d]==edge['support']and cost==edge['paid']==paid and k==code
        cnt.update(compact_edges=1,successors=n,mid=int(code==13),self_loss=paid if code==14 else 0)
        hp-=paid
        if hp:assert bool(pending)==(code not in (6,13)and y is not None)
        s=y
    assert s is None and next(parts,None)is None and 64-hp==data['loss']
    return dict(data,artifacts=cnt,support_hash=sha(raw(digests)))
def one(p,u,inp,v,cfg,z):
    if v['arm']=='X':return check_x(p,u,inp,v,cfg)
    return replay2.basic(p,inp,v,u.large,z['Cplus'])
def cold():
    z=unlock3();plan=list(math3.read(Z3/'plan.csv'))
    d=read(Z3/'done.json');assert d['lock']==hashfile(Z3/'freeze.json')
    assert plan==plan3(z['aliases']['seeds'])
    aliases=sum([v for s,v in z['aliases']['seeds']],[])
    assert len(set(aliases))==432 and all(ids(s)==v for s,v in z['aliases']['seeds'])
    p=Probe('g3');u=X('x2');start=time.monotonic()
    try:
        for idx in range(6):
            dest=f'cold/dev{idx}.gz'
            if (Z3/dest).exists():continue
            y=read(Z3/f'pilot/{idx}.gz');r=check_x(p,u,y['inp'],y['arms']['X'],y['config']);put3(dest,r)
        for j,r in enumerate(plan):
            name=f'check/{j:02}.gz';dest=f'cold/{j:02}.gz'
            assert hashfile(Z3/name)==d['refs'][name]
            if (Z3/dest).exists():continue
            y=read(Z3/name);v=y['record'];inp=y['inp'];s=int(r['master']);i=int(r['enc'])
            assert r==y['r']and inp==req(s,i,1 if r['deck']=='R'else 3)
            assert r['arm']=={'g6':'G6','plus':'Cplus','X':'X'}.get(v.get('arm'),r['arm'])
            if 'error'in v:
                put3(dest,dict(r=r,error=v['error']));continue
            row=one(p,u,inp,v,z['X'],z)
            assert not row['potions'] and row['steps']==len(v['row']['tape'])
            loss_self=sum(b for b in (e['paid'] if e['code']==14 else 0 for e in v['row'].get('edges',[])))
            if v['arm']=='plus':loss_self=sum(e['price']for e in v['row']['states']if e['label']=='Bloodletting')
            if v['arm']=='X':
                calls=[a for part in v['row']['parts']for a in part['tries']]
                times=[a['ns']for a in calls];aborts=sum(a['ns']for a in calls if not a['path'])
            elif v['arm']=='plus':
                calls=[q for e in v['row']['states']for q in e['quote']]
                times=[a['wall']for a in calls];aborts=sum(a['wall']for a in calls if 'act'not in a['answer'])
            else:
                calls=[a for part in v['row']['log']['parts']for a in part['tries']+([part['previous']]if part['previous']else [])]
                times=[a['ns']for a in calls];aborts=sum(a['ns']for a in calls if not a['path'])
            put3(dest,dict(r=r,**row,environment=v['physical'],verification='FULL',self_loss=loss_self,times=times,aborted_ns=aborts))
        print('cold',len(plan),time.monotonic()-start,now())
    finally:p.close();u.close()
if __name__=='__main__':cold()
