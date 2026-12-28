"""Same full native prefix, replan at the observed segment boundary only."""
from series5 import *
import physical4 as ph
gg=ph.gg
t=ph.init()
env5.OUT=t.b.OUT=t.c.OUT=OUT
env5.DOC=t.b.DOC=t.c.DOC=DOC
import roll8,wire8
def plan(svc,g,s,f,room,arm,limit,at,audit=False):
    assert not s[124] and not g.init[124]
    v=gg.req(svc[2],g,s,'live5',[*old.cfg(),at,*(ARMS[arm]if at==0 else []),f['board']['hp']])
    z=v['T'][0]
    if z[4]in (1,2):assert v['K'][0][5]<f['board']['hp']
    return dict(path=gg.unpackword(z[1],z[2]),ctrl=v)
def live():
    z=lock();gg.plan=plan;rows=group('native')
    for r in rows:
        assert not (set(r['cards'])&wire8.HEAL_CARDS or set(r['pots'])&wire8.HEALTH or set(r['relics'])&{'RedSkull','LizardTail','DemonTongue'})
    start=elapsed()
    with t.worker8('end8')as u,serve()as p:
        h=gg.Host('n1');anchor=t.b.Price()
        try:
            svc=(h,u,p,None)
            f,g=h.start(rows[0])
            roll8.compare8(g,g.init,u,f)
            z0=plan(svc,g,g.init,f,rows[0]['room'],'B',96,0)
            print('all start and first public root',elapsed()-start)
            for i,_,k,w,e in z['roster']['native']:
                path=f'native/{i}.gz'
                if (OUT/path).exists():continue
                r=rows[i];assert r['entry']==e and r['master']==w and k==0
                games={}
                for a in rotation(['P','B','X'],i):
                    try:
                        v=ph.pc.conditional(anchor,r,h,0)if a=='P'else gg.fight(svc,r,0,a,96)
                        games[a]=v
                    except Exception:games[a]=dict(error=traceback.format_exc()[-1100:])
                    if 'error'in games[a]:print(i,a,games[a]['error'])
                result=dict(i=i,k=k,entry=e,world=w,games=games)
                if any('error'in v for v in games.values()):
                    save(f'errors/live-{i}-{time.time_ns()}.gz',result)
                    raise RuntimeError('same key required')
                save(path,result)
                if i%4==0:print(i,elapsed()-start)
        finally:anchor.engine.close();h.close()
def full():
    z=lock();g=t.b.Probe('g3');c=Counter()
    try:
        for i,r in enumerate(group('native')):
            q=get(f'native/{i}.gz')
            assert (i,0,0,q['world'],q['entry'])==tuple(z['roster']['native'][i])
            games=q['games'];assert set(games)=={'P','B','X'}
            for a,v in games.items():
                seq=g(**gg.coords(r),actions=v['tape'])
                assert len(seq)==1+len(v['tape']) and seq[0]['enc'][:2]==[r['enc'],r['room']]
                assert seq[-1]['settled']==v['settled'] and v['death']==(v['settled']==0)
                assert [u['detail'][j]for u,j in zip(seq,v['tape'])]==v['moves']
                assert [u['paid']for u in seq[1:]]==v['events']
                assert v['loss']==sum(max(0,x-y)for u in seq[1:]for x,y in u['paid'])
                assert v['drink']==sum(m.startswith('DrinkPotion')for m in v['moves'])
                if a!='P':
                    assert v['entry']==seq[0]['board']['hp']
                    active=False
                    for ix,d in enumerate(v['decisions']):
                        at=d['at'];fee=sum(max(0,x-y)for ev in v['events'][at:]for x,y in ev)
                        assert seq[at]['board']['hp']==d['life'] and seq[at]['board']['turn']==d['turn']
                        b=d['ctrl']['T'][0]
                        assert b[0]==ix and path(b)==d['path']
                        if b[4]==1:
                            assert a=='X' and not active
                            active=True;c['take']+=1
                            assert games['B']['tape'][:at]==v['tape'][:at] and not v['death']
                            assert d['ctrl']['J'][0][2]==0 and d['ctrl']['J'][0][3]==d['ctrl']['J'][0][4]
                        if active:
                            assert b[4]in (1,2) and fee<=d['ctrl']['K'][0][5]<d['life']
                            assert b[3]==sum(max(0,x-y)for x,y in v['events'][at])
                        else:assert b[4]==0
                    if a=='X' and not active:assert v['tape']==games['B']['tape']
                    if a=='B':assert v['tape']==ro(f'native/{i}.gz')['games']['E58']['tape']
                c['games']+=1;c['moves']+=len(v['moves'])
    finally:g.close()
    print(c);save('checks/full.json',c)
if __name__=='__main__':
    for a in sys.argv[1:]:globals()[a]()
