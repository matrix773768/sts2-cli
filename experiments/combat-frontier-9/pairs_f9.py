"""Score the union, recover any missing prefix by a real continuation, then re-execute every tape."""
from host9 import *
from teacher8 import teacher,continuation,paired
from pilot9 import turns
def compact(b):
    return {k:b[k]for k in ('hp','turn','round','block','powers','enemies','phase','energy','hand')}
def run(part='0',total='1'):
    verify('PAIRS');start=tick('obs',True)
    players={r['id']:b for r,b in subset('reserve')}
    cases=get(W/'picks.json')[int(part)::int(total)]
    ct=Counter()
    with closing(teacher())as e,closing(h.port.Paired())as ob:
        for m in cases:
            o=m['o'];n=o['n'];b=players[o['id']];j=o['step']
            q=W/f'paired/{n}.gz'
            if q.exists():assert get(q)['plan']==m;continue
            assert digest(W/f'fixed/{n}.gz')==m['sha']
            prev=U/f'paired/T/{n}.gz';past=get(prev)
            assert past['plan']['o']==o
            old={(s['a'],s['key']):s for s in past['trials']}
            data=[];root=None
            for u in range(16):
                key=75181*10**10+n*1000000+u*7919
                for a in m['test'][::(-1 if u%2 else 1)]:
                    seq=o['prefix']+o['words'][a];z=old.get((a,key));fresh=z is None
                    mark=time.perf_counter()
                    if fresh:
                        x=continuation(e,b,seq,j,key)
                        z=dict(a=a,key=key,u=u,tape=x['tape'][j:],hp=x['settled'],s=time.perf_counter()-mark)
                    assert z['u']==u
                    tape=o['prefix']+z['tape']
                    assert tape[:len(seq)]==seq
                    t=time.perf_counter()
                    frames=paired(ob,b,tape,j,key)
                    assert [v['index']for v in frames[1:]]==tape and frames[-1]['settled']==z['hp']
                    current=h.sig([frames[j][k]for k in ('board','detail','deck')])
                    if root is None:root=current
                    assert current==root
                    events=frames[j:];boards=turns(events)
                    assert boards[0]['turn']==o['turn']
                    paid=Counter()
                    for left,right in zip(events,events[1:]):
                        paid[left['board']['turn']-o['turn']]+=sum(max(0,x-y)for x,y in right['paid'])
                    tr=[compact(s) for s in boards[:6]]
                    data.append(dict(z,fresh=fresh,frames=tr,paid=paid,finish=h.sig(frames[-1]),replay=time.perf_counter()-t))
                    ct['new' if fresh else 'seen']+=1
                if u%4==3:guard(False)
            log(q,dict(plan=m,source=digest(prev),root=root,trials=data))
            tick('obs')
            if n%12<int(total):print(part,n,ct,flush=True)
    log(H/('observe'+str(part)+'.json'),dict(start=start,end=tick('obs'),count=ct))
    print(part,ct)
if __name__=='__main__':run(*sys.argv[1:])
