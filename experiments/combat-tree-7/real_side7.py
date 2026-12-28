"""Native supplement using only the unmodified historical TREE-4 evaluator."""
from attribution7 import frozen4,ARMS,check_plan
from real7 import *
SIDE=['P','base','retry','fuel']
def plan4(svc,g,s,f,room,arm,limit,at,audit=False):
    assert not s[124] and not g.init[124] and f['board']['hp']>0
    r=dict(code=list(g.code),state=list(g.init))
    v=frozen4(svc[2],r,0,*ARMS[arm],s=s)
    u=old.roots(v)[0];assert u['s']==list(s)
    return dict(path=gg.unpackword(u['path'],u['l']),n=u['n'],choice=u['idx'],paid=u['c'],public=s)
def run4():
    z=lock();check_plan();gg.plan=plan4;rows=group('native')
    with t.worker8('end8')as u,old.serve('v1',MODELS)as p:
        h=gg.Host('n1');anchor=t.b.Price()
        try:
            svc=(h,u,p,None);f,g=h.start(rows[0]);roll8.compare8(g,g.init,u,f)
            plan4(svc,g,g.init,f,rows[0]['room'],'base',96,0)
            for i,_,k,w,e in z['old']:
                dest=OUT/f'side/native/{i}.gz'
                if dest.is_file():continue
                r=rows[i];assert r['entry']==e and r['master']==w and k==0
                games={}
                for arm in rotate(SIDE,i):
                    try:v=ph.pc.conditional(anchor,r,h,0)if arm=='P'else gg.fight(svc,r,0,arm,96)
                    except Exception:v=dict(error=traceback.format_exc()[-1500:])
                    games[arm]=v
                    if 'error'in v:
                        save(f'errors/native-side-{i}-{time.time_ns()}.gz',games)
                        raise ValueError(v['error'])
                save(dest,dict(i=i,w=w,entry=e,games=games))
                if i%8==0:print(i,watch())
        finally:anchor.engine.close();h.close()
def read4():
    lock();rows=group('native');g=t.b.Probe('g3');ledger=[];out=[]
    try:
        for i,r in enumerate(rows):
            x=get(f'side/native/{i}.gz');assert x['entry']==r['entry']and x['w']==r['master']
            q=x['games'];anchor=q['P']['clock']['wall']
            for arm in SIDE:
                v=q[arm];frames=g(**gg.coords(r),actions=v['tape'])
                assert len(frames)==len(v['tape'])+1 and frames[-1]['settled']==v['settled']
                assert [u['detail'][j]for u,j in zip(frames,v['tape'])]==v['moves']
                assert v['events']==[f['paid']for f in frames[1:]]
                assert v['loss']==sum(max(0,b-a)for f in frames[1:]for b,a in f['paid'])
                assert v['drink']==sum(m.startswith('DrinkPotion')for m in v['moves'])
                if arm in ('base','P'):assert v['tape']==get(f'native/{i}.gz')['games']['P'if arm=='P'else 'B']['tape']
                if arm!='P':
                    for d in v['decisions']:
                        assert d['life']==frames[d['at']]['board']['hp']and d['turn']==frames[d['at']]['board']['turn']
                        if not v['death']:assert d['paid']==sum(max(0,b-a)for f in v['events'][d['at']:d['at']+len(d['path'])]for b,a in f)
                ledger.append(dict(arm=arm,i=i,enc=r['enc'],loss=v['loss'],doses=v['drink'],settled=v['settled'],death=int(v['death']),
                    changed=int(v['tape']!=q['base']['tape']),ms=v['clock']['wall']/1e6,ratio=v['clock']['wall']/anchor,actions=len(v['tape'])))
    finally:g.close()
    for arm in SIDE:
        a=[u for u in ledger if u['arm']==arm]
        out.append(dict(arm=arm,n=len(a),deaths=sum(u['death']for u in a),paid=mean(u['loss']for u in a),life=mean(u['settled']for u in a),
             doses=sum(u['doses']for u in a),changed=sum(u['changed']for u in a),ms=mean(u['ms']for u in a),ratio=max(u['ratio']for u in a),
             steps=sum(u['actions']for u in a)))
    table('SIDE-REAL.csv',ledger);table('SIDE-NATIVE.csv',out);print(out)
if __name__=='__main__':run4();read4()
