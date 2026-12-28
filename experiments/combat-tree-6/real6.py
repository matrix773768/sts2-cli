"""Same full native prefix, replan at the observed segment boundary only."""
from match6 import *
import physical4 as ph
gg=ph.gg
t=ph.init()
env5.OUT=t.b.OUT=t.c.OUT=OUT
env5.DOC=t.b.DOC=t.c.DOC=DOC
import roll8,wire8
def plan(svc,g,s,f,room,arm,limit,at,audit=False):
    assert not s[124] and not g.init[124]
    v=gg.req(svc[2],g,s,'native6',[*old.cfg(),at,*(PROGRAM['P'if arm=='R'else 'B']if at==0 else []),f['board']['hp']])
    z=v['T'][0]
    assert not v.get('F')and z[4]in (0,1,2)
    if z[4]==1:assert v['J'][0][9]<f['board']['hp'] and v['J'][0][8]<v['J'][0][5]
    return dict(path=gg.unpackword(z[1],z[2]),ctrl=v)
def live():
    z=lock();gg.plan=plan;rows=group('native')
    for r in rows:
        assert not (set(r['cards'])&wire8.HEAL_CARDS or set(r['pots'])&wire8.HEALTH or set(r['relics'])&{'RedSkull','LizardTail','DemonTongue'})
    start=elapsed()
    with t.worker8('end8')as u,serve(TAG)as p:
        h=gg.Host('n1');anchor=t.b.Price()
        try:
            svc=(h,u,p,None)
            f,g=h.start(rows[0])
            roll8.compare8(g,g.init,u,f)
            z0=plan(svc,g,g.init,f,rows[0]['room'],'B',96,0)
            cold=elapsed()-start
            if not (OUT/'cold/native.json').is_file():save('cold/native.json',dict(start_s=cold,first=z0))
            for i,_,k,w,e in z['native']:
                path=f'native/{i}.gz'
                if (OUT/path).exists():continue
                r=rows[i];assert r['entry']==e and r['master']==w and k==0
                games={}
                for a in rotate(['P','B','R'],i):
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
            assert (i,0,0,q['world'],q['entry'])==tuple(z['native'][i])
            games=q['games'];assert set(games)=={'P','B','R'}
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
                            assert a=='R' and not active
                            active=True;c['take']+=1
                            assert games['B']['tape'][:at]==v['tape'][:at] and not v['death']
                            j=d['ctrl']['J'][0]
                            assert j[2]!=j[3]==j[7] and j[8]<j[5]and j[9]<d['life']
                            assert fee<=j[9]
                        if active:
                            assert b[4]in (1,2)and fee<d['life']
                            assert b[3]==sum(max(0,x-y)for u in v['events'][at:at+b[2]]for x,y in u)
                        else:assert b[4]==0
                    if a=='R' and not active:assert v['tape']==games['B']['tape']
                    if a=='B':assert v['tape']==ro(f'native/{i}.gz')['games']['E58']['tape']
                if a in ('B','P'):assert v['tape']==prev(f'native/{i}.gz')['games'][a]['tape']
                c['games']+=1;c['moves']+=len(v['moves'])
    finally:g.close()
    print(c);save('checks/full.json',c)
if __name__=='__main__':
    for a in sys.argv[1:]:globals()[a]()
