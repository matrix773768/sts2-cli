"""Replay the observed partial fight only. No new action, new search, replacement or handoff."""
from corerun import *
import host10 as h
def reproduce():
    verify()
    m=h.math8.m;key='paired/T/0467.gz'
    original=get(key);x=original['result'];w=x['world'];r=x['fights'][-1]
    assert x['status']=='ResearchGap'and w['steps']==r['offset']==33
    assert original['token']==digest(OUT/'freeze.json')
    d=r['detail'];assert len(d['tape'])==2 and r['used']==0
    args=dict(seed=w['world'],prefix=w['tape'],init=True)
    assert h.math8.inputs()==ten.get('freeze.json')['binds']['assets']
    out=dict(record=digest(OUT/key),entry=w['ov_fights'][-1]['enc'],codes=d['codes'],moves=d['moves'],boards=[],tests=[])
    with h.math8.t.worker8('end8')as solver,closing(h.math8.life8.Life())as src:
        f=m.open_live(src,args)
        assert not h.math8.live_gate(f,solver)
        g=m.Game8(f);s=g.init
        out['boards'].append(f['board'])
        for j,(a,i)in enumerate(zip(d['codes'],d['tape'],strict=True)):
            act=m.compare8(g,s,solver,f)
            assert act[a]==i and d['moves'][j]==f['detail'][i]
            nxt,=src(actions=[i])
            out['boards'].append(nxt['board'])
            def check(kind,func):
                try:
                    y=func()
                    out['tests'].append(dict(j=j,which=kind,ok=True));return y
                except Exception as e:
                    fr=traceback.extract_tb(e.__traceback__)
                    out['tests'].append(dict(j=j,which=kind,ok=False,kind=type(e).__name__,
                        stack=[[Path(s.filename).name,s.name,s.lineno,s.line]for s in fr],detail=traceback.format_exc()))
            y=check('advance',lambda:m.advance(g,s,a,solver,f['board']['hp'],nxt,[0]*3))
            if not y:
                check('edge',lambda:m.edge8(g,s,a,solver,f['board']['hp'],nxt))
                break
            s=y[0];f=nxt
        else:check('post-menu',lambda:m.compare8(g,s,solver,f))
    info('replay',[(r['j'],r['which'],r['ok'],r.get('stack',[None])[-1])for r in out['tests']],save('gap.gz',orjson.dumps(out,option=orjson.OPT_NON_STR_KEYS)))
if __name__=='__main__':reproduce()
