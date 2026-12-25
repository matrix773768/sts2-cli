"""Decision-front receipts. Strictly compare full native action paths at an identical public root.
No projected endpoint, no union of paths created by a later decision and no branch after an unrevealed event.
"""
from nengine import *
import re
def policy(arm):
    if arm=='P':return dict(P)
    if arm=='W':return dict(WIDTH)
    # P96: width-only control. S: proposal observer, N: DP, T: separate conserve-only postdecision.
    v=re.fullmatch(r'([PSNT])([0-9]+)(?:m([0-9]+))?(?:k([0-9]+))?(?:b([0-9]+))?',arm)
    assert v,arm
    k,n,m,u,b=v.groups()
    cap=int(n);assert 8<=cap<=3072
    cfg=dict(P,cap=cap)
    if k=='P':return cfg
    cfg.update(night=int(m or (1 if k=='S' else 2)),nlines=int(u or 12),nwork=int(b or 768))
    if k=='T':cfg['ntie']=True
    return cfg
def condition(b,n):
    f=b['expected']
    assert 0<=n<len(f['actions']) and f['entry_step']==len(b['prefix'])
    assert all(step==len(b['prefix'])+j for j,(step,i,_) in enumerate(f['actions']))
    return [i for _,i,_ in f['actions'][:n]]
def locator(b):
    return sig([b['hash'],b['entry'],b['enc'],b['public'],b['act'],b['idx'],b['room']])
def category(p):
    b=p['board']
    return dict(enemies=sum(x['hp']>0 for x in b['enemies']),hp=b['hp'],potions=len(b['potions']),turn=b['round'],
                pending=b['choice'] is not None,energy=b['energy'],hand=len(b['hand']),legal=len(p['legal'])-int(p['masked']is not None),
                deck=sum(x[1] for x in b['bag']),power=[v[0] for e in b['enemies'] for v in e['powers']])
def compact(a):
    w=a['world'];p=w['por'];z=head(a);sub=z['submission'];pub=sub['public']
    x=z.get('nplan',{});opts=z.get('options',[])
    assert len(opts)==z['count']
    scores=z.get('scores')
    assert (scores is not None)==(len(opts)>=2)
    allscores=scores if scores is not None else [None]*len(opts)
    matches=set(x.get('pure',[]))
    meters=x.get('metrics') or [[None,None,None]]*len(opts)
    pts=x.get('points') or [None]*len(opts)
    outcomes=[]
    for i,(o,sc,t,pre) in enumerate(zip(opts,allscores,meters,pts,strict=True)):
        end=o['end'];t0=t[0]
        kind='C' if not end.get('terminal') else ('win' if end['hp']>0 else 'death')
        # t[1] is paid action count only if measurements or conservation were enabled.
        outcomes.append([o['actions'],kind,sc,end['hp'],o['rank'],i in matches,t0,t[1],pre])
    queued=sub['committed']
    idx=None
    if queued:
        idx,=[i for i,x0 in enumerate(outcomes) if x0[0]==queued]
        assert idx==z.get('ntie',[None,z.get('chosen',z.get('chance_override'))])[-1]
        assert queued[0]==sub['lead']
    pre=[[o['prefix']+[o['reveal_action']],o['event'],o['reference'],o['binding']['kind'],o['binding'].get('card')]
         for o in z.get('prefixes',[]) if 'event' in o]
    assert not any(o[0]==[] for o in outcomes)
    assert len({tuple(o[0]) for o in outcomes})==len(outcomes)
    c=p['cHead'];r=a['result']
    public=sig(pub)
    return dict(version=1,position=public,group=category(pub),outcomes=outcomes,reveals=pre,lead=sub['lead'],chosen=idx,
        idx=z.get('chosen'),alternative=z.get('chance_override'),tie=z.get('ntie'),ref=z.get('actor'),replaced=z.get('por_replaced'),
        light=x.get('counter',{}),scope=x.get('scope','off'),lookup=x.get('lookup'),agenda=x.get('agenda'),stats=z['stats'],
        bill=dict(strategy=a['policy_ns'],wall=a['wall'],proposal=z['proposer'][0],cycles=z['proposer'][1],genwall=z['generation_ns'],
          crows=sum(n for k,n in c.items()if k.endswith('/batch')),calls=sum(n for k,n in c.items()if k.endswith('/calls')),
          b=sum(len(q['samples'])for q in r['b_receipts']),c=sum(len(q['samples'])for q in r['c_receipts']),
          more=len(p.get('additional',[])),native=p['paid'],licenses=c,lanes=a['lanes'],weights=p.get('pack',{})))
def essentials(u):
    return sig([u[k] for k in ('position','lead','chosen','reveals')]+[[v[:6] for v in u['outcomes']]])
def test():
    for i in range(8):
        for arm in ('P','Width'):
            for suffix in ('cut','shadow'):
                a=read(T/f'trial/trial2/{i}-{arm}-{suffix}.gz')
                m=compact(a)
                if suffix=='cut':print(i,arm,m['chosen'],len(m['outcomes']),len(m['reveals']))
if __name__=='__main__':test()
