"""Native first-act comparison. P uses the same step-zero observer on every entry."""
from match4 import *
sys.path.insert(1,str(HOME.parent/'combat-tree-3'))
import games3 as gg, condition3 as pc
env5.OUT=OUT;env5.DOC=DOC
original=gg.plan
def plan(svc,g,s,f,room,arm,limit,at,audit=False):
    if arm in ('E','r','M','m'):return original(svc,g,s,f,room,arm,limit,at,audit)
    wire=gg.req(svc[2],g,s,'vine',[*cfg(*settings[arm]),0,0])
    z=wire['D'][0]
    assert not z[22]
    return dict(path=gg.unpackword(z[3],z[4]),ix=z[2],n=z[1],F=wire['F'],head=z[:10],steps=z[21])
def init():
    t=gg.base()
    t.b.OUT=t.c.OUT=OUT
    t.b.DOC=t.c.DOC=DOC
    assert env5.OUT==OUT and gg.OUT==H
    return t
def live():
    global settings
    x=lock();t=init()
    import roll8
    gg.plan=plan;settings=x['arms']
    assert settings['S51']==[7,50] and settings['S173']==[8,50]
    labels={'E58':'E','M5051':'M','M50173':'m'}
    rows=group('native')
    st=elapsed()
    with t.worker8('end8')as u,serve('v1',x['models'])as p:
        h=gg.Host('n1');anchor=t.b.Price()
        try:
            svc=(h,u,p,None)
            f,g=h.start(rows[0])
            roll8.compare8(g,g.init,u,f)
            for a in ['E','M','S51','S173','r']:plan(svc,g,g.init,f,rows[0]['room'],a,96,0)
            print('cold + first public root',elapsed()-st)
            for i,k,key,w,e in x['data']['native']:
                r=rows[i];assert r['entry']==e and r['master']==w and key==0
                path=f'native/{i}.gz'
                if (OUT/path).is_file():continue
                games={}
                for a in rotation(x['tags'],i):
                    try:
                        if a=='P':v=pc.conditional(anchor,r,h,key)
                        else:v=gg.fight(svc,r,key,labels.get(a,a),96)
                        games[a]=v
                    except Exception:games[a]=dict(error=traceback.format_exc()[-1024:])
                    if 'error'in games[a]:print(i,a,games[a]['error'])
                save(path,dict(i=i,entry=e,world=w,key=key,games=games))
                if i%4==0:print(i,elapsed()-st)
        finally:anchor.engine.close();h.close()
def later():
    x=lock();binary=B/'native/live1/nnue5.exe'
    assert digest(binary)==get(binary.parent/'meta.json')['sha']
    with subprocess.Popen([binary],stdin=-1,stdout=-1,env=dict(os.environ,MODELS_N5=weights(x['models'][:4]),RUST_MIN_STACK='16777216'))as p:
        for j,r in enumerate(x['later']):
            i=r['i']
            path=f'later/{j}.gz'
            if (OUT/path).is_file():continue
            pre=(get(B/f'prefix/{i}.gz')['actions']+get(B/f'arrival/arrive/{i}.gz')['ext'])[:r['off']]
            q=dict(r,cmd='real',seed=r['world'],actions=pre,ids=[0],arms=[[m,False]for m in range(4)])
            v=json.loads(gg.post(p,raw(q)))
            if 'error'in v:print('unresolved',j,v['error'])
            else:
                for a in v['runs'][0]:
                    if 'error'in a:print('unresolved',j,a['error']);continue
                    assert a['loss']==sum(max(0,s-t)for s,t in a['events'])
            save(path,dict(q=q,v=v))
        p.stdin.close()
        assert p.wait()==0
if __name__=='__main__':
    for act in sys.argv[1:]:globals()[act]()
