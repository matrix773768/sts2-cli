"""Route a public state once. Keep late offers separate from fixed dictionaries."""
from gate5 import *
import delaygate5 as dg,oplus5 as bg
def route(k,domain):
    q=screen(k,domain)
    f=real(k,domain)
    if q['joint']:return dict(q,agent='finite'if q['finite']else 'fixed')
    kind='none'
    try:
        if dg.eligible(f):kind='defer'
        elif any(z['kind']=='InfernalBlade' for z in f['deck']) and ids(f['board'])in [ids(real(z)['board'])for z in (29194,29202,30962)] and bg.legal_scope(f,True):kind='blade'
    except (ValueError,KeyError,IndexError,AssertionError,TypeError,OverflowError,StopIteration):kind='none'
    if kind!='none':q.update(deck=1,enemy=1,other=1,joint=1,union=1,enemy_deck=1,missing='-')
    return dict(q,agent=kind)
def cohort(domain):return [route(k,domain)for k in roots(domain)]
def record(k,domain,kind):
    if kind=='defer':return J/f'delayed/dq2/{domain}/{k}.gz'
    if kind=='blade':return J/f'blade/bo4/{domain}/{k}.gz'
    return paths(k,'wide40'if domain=='dev'else 'frozen',domain)
def review_dev():
    out=cohort('dev')
    for w in out:
        agent=w['agent']
        p=record(w['rank'],'dev',agent);v=read(p)
        if agent=='blade':assert v['checked']and len(v['random'])==12
        if agent=='defer':assert v['passed']and len(v['jitter'])==12
        if agent in ['fixed','finite']:assert v.get('pass_all')and len(v['random'])==12
    print(Counter(z['agent']for z in out),[v['rank']for v in out if v['agent']=='none'],now())
    return out
def admit_ex():
    cfg=locked()
    q=cohort('transfer')
    assert len(q)==43 and read(J/'coverage/first-screen.json')==[screen(w['rank'],'transfer')for w in q]
    store('coverage/portfolio.json',q)
    print(Counter(r['agent']for r in q),now())
def special():
    cfg=locked()
    assert read(J/'coverage/portfolio.json')==cohort('transfer')
    for r in read(J/'coverage/portfolio.json'):
        k=r['rank'];a=r['agent']
        if a not in ['defer','blade']or record(k,'transfer',a).exists():continue
        safe(15e9)
        if a=='defer':dg.qualify(k,'transfer',cfg['adapter'],'dq2',10)
        if a=='blade':bg.free_play(cfg['blade']['version'],'bo4',k,'transfer',10)
if __name__=='__main__':
    if sys.argv[1]=='dev':review_dev()
    if sys.argv[1]=='admit':admit_ex()
    if sys.argv[1]=='special':special()
