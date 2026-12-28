"""Historical native paired replay. Same P, cold G3 full audit, no training access."""
from match7 import *
import physical4 as ph
gg=ph.gg
t=ph.init()
env5.OUT=t.b.OUT=t.c.OUT=OUT
env5.DOC=t.b.DOC=t.c.DOC=DOC
import roll8,wire8
def plan(svc,g,s,f,room,arm,limit,at,audit=False):
    hp=f['board']['hp']
    assert not g.init[124] and not s[124]
    cfg=old.cfg()
    cmd='native_mix7'if arm=='D'else 'native7'
    use={'D':R6PLAN+exact_low(),'B':param(),'F':adaptive()['fast']}[arm]
    v=gg.req(svc[2],g,s,cmd,[*cfg,at,*(use if at==0 else []),hp])
    assert not v.get('F')and not v.get('F7')
    y=v['T'][0]
    assert y[0]==at and y[4]in(0,1,2,3,5,6,7)
    if y[4]==6:
        j=v['J'][-1]
        assert j[4]==1 and j[9]<hp and j[8]<j[5]
    if y[4]in(1,3,5):
        j=v['J7'][-1]
        assert j[2]==y[4]and j[17]<hp and j[24]==hp
        if y[4]==3:assert j[18]==0 and j[16]==0 and arm=='F'
        else:assert j[16]<j[11]
    return dict(path=gg.unpackword(y[1],y[2]),ctrl=v,public=s)
def live():
    z=lock();gg.plan=plan;rows=group('native')
    for r in rows:
        assert not (set(r['cards'])&wire8.HEAL_CARDS or set(r['pots'])&wire8.HEALTH or set(r['relics'])&{'RedSkull','LizardTail','DemonTongue'})
    startat=elapsed()
    with t.worker8('end8')as u,serve(TAG)as p:
        h=gg.Host('n1');anchor=t.b.Price()
        try:
            svc=(h,u,p,None)
            f,g=h.start(rows[0]);roll8.compare8(g,g.init,u,f)
            z0=plan(svc,g,g.init,f,rows[0]['room'],'B',96,0)
            if not (OUT/'cold/native.json').is_file():save('cold/native.json',dict(start_s=elapsed()-startat,first=z0))
            for i,_,k,w,e in z['old']:
                dest=f'native/{i}.gz'
                if (OUT/dest).exists():continue
                r=rows[i];assert r['entry']==e and r['master']==w and k==0
                games={}
                for name in rotate(z['native'],i):
                    try:
                        v=ph.pc.conditional(anchor,r,h,0)if name=='P'else gg.fight(svc,r,0,name,96)
                        games[name]=v
                    except Exception:games[name]=dict(error=traceback.format_exc()[-1400:])
                    if 'error'in games[name]:print(i,name,games[name]['error'])
                record=dict(i=i,k=k,world=w,entry=e,games=games)
                if any('error'in v for v in games.values()):
                    save(f'errors/native-{i}-{time.time_ns()}.gz',record)
                    raise RuntimeError('same key required')
                save(dest,record)
                if i%4==0:print(i,elapsed()-startat,watch())
        finally:anchor.engine.close();h.close()
def full():
    z=lock();reader=t.b.Probe('g3');c=Counter();audit=[]
    try:
        for i,r in enumerate(group('native')):
            q=get(f'native/{i}.gz')
            assert (i,0,0,q['world'],q['entry'])==tuple(z['old'][i])
            games=q['games'];assert set(games)==set(z['native'])
            for arm,v in games.items():
                seq=reader(**gg.coords(r),actions=v['tape'])
                assert len(seq)==1+len(v['tape']) and seq[0]['enc'][:2]==[r['enc'],r['room']]
                assert seq[-1]['settled']==v['settled'] and v['death']==(v['settled']==0)
                assert [u['detail'][j]for u,j in zip(seq,v['tape'])]==v['moves']
                assert [u['paid']for u in seq[1:]]==v['events']
                assert v['loss']==sum(max(0,x-y)for u in seq[1:]for x,y in u['paid'])
                assert v['drink']==sum(a.startswith('DrinkPotion')for a in v['moves'])
                active=False;source=0;at_start=-1
                if arm!='P':
                    assert v['entry']==seq[0]['board']['hp']
                    assert v['drink']==sum(x in DRINK for x in v['codes'])
                    for ix,d in enumerate(v['decisions']):
                        at=d['at'];fee=sum(max(0,x-y)for ev in v['events'][at:]for x,y in ev)
                        assert seq[at]['board']['hp']==d['life']and seq[at]['board']['turn']==d['turn']
                        tr=d['ctrl'];b=tr['T'][0]
                        assert b[0]==ix and path(b)==d['path']and code(d['public'])==b[14]
                        if b[4]in (1,3,5,6):
                            assert arm in ('D','F')and not active
                            active=True;source=b[4];at_start=at;c['take']+=1
                            assert games['B']['tape'][:at]==v['tape'][:at] and not v['death']
                            if b[4]==6:worst=tr['J'][0][9]
                            else:worst=tr['J7'][-1][17]
                            assert fee<=worst<d['life']
                        if active:
                            assert b[4]in (1,2,3,5,6,7) and fee<d['life']
                            if source==3:assert not set(v['codes'][at:])&(DRINK|DROP)
                        else:assert b[4]==0
                        assert b[3]==sum(max(0,x-y)for u in v['events'][at:at+b[2]]for x,y in u)
                    if not active:assert v['tape']==games['B']['tape']
                if arm in ('B','P'):assert v['tape']==past(f'native/{i}.gz')['games'][arm]['tape']
                c['games']+=1;c['moves']+=len(v['moves'])
                audit.append(dict(i=i,arm=arm,enc=r['enc'],loss=v['loss'],life=v['settled'],dead=int(v['death']),drink=v['drink'],
                    ms=v['clock']['wall']/1e6,ratio=v['clock']['wall']/games['P']['clock']['wall'],step=at_start,source=source,
                    moves=len(v['moves']),changed=int(v['tape']!=games['B']['tape']),gain=games['B']['loss']-v['loss']))
    finally:reader.close()
    print(c);save('check/full.json',c);table('REAL.csv',audit)
    summary=[]
    for arm in z['native']:
        rows=[q for q in audit if q['arm']==arm]
        summary.append(dict(arm=arm,n=len(rows),deaths=sum(q['dead']for q in rows),mean=mean(q['loss']for q in rows),
         life=mean(q['life']for q in rows),doses=sum(q['drink']for q in rows),changed=sum(q['changed']for q in rows),
         policies=sum(q['source']>0 for q in rows),ms=mean(q['ms']for q in rows),max_ratio=max(q['ratio']for q in rows),
         above20=sum(q['ratio']>20 for q in rows)))
    print(summary);table('NATIVE.csv',summary)
if __name__=='__main__':
    for arg in sys.argv[1:]:globals()[arg]()
