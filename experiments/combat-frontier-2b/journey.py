"""Locate real prefix and real consequences of the largest nominal corrections."""
from native import *
def compact_view(board):
    return dict(turn=board['turn'],hp=board['hp'],energy=board['energy'],block=board['block'],
        enemy='/'.join(t['kind'].split('"')[1]for t in board['enemies']),
        alive='/'.join(str(t['hp'])for t in board['enemies']),
        attack='/'.join(str(t['attack'])for t in board['enemies']),
        powers='/'.join(str(t['powers'])for t in board['enemies']),
        hand='/'.join(u['kind']+'+'*u['level']for u in board['hand']))
def trace():
    values=rows(DOC/'FINAL-96-SITES.csv')
    sites=[z for z in values if z['arm']=='own']
    picks={int(op(sites,key=lambda v:float(v[field]))['j'])for field in ['actual','hp']for op in (min,max)}
    picks.update([3,25])
    picks=sorted(picks);print(picks)
    records=[];beats=[];summary=[]
    with closing(port.Paired())as probe:
        for j in picks:
            own=next((v for v in sites if int(v['j'])==j),None)
            at=int(own['at'])if own else 0
            for arm in ['T','own','plain']:
                z=data(answer('native',j,arm));y=z['result'];r=z['r']
                if arm=='T':ref=y
                seq=probe(**port.req(r),actions=y['tape'],init=True)
                assert y['settled']==seq[-1]['settled']
                turns={}
                for k,f in enumerate(seq[:-1]):
                    s=compact_view(f['board'])
                    turn=s['turn'];idx=y['tape'][k];action=f['menu'][idx]
                    records.append(dict(j=j,arm=arm,at=k,idx=idx,action=action,**s))
                    if turn not in turns:turns[turn]=dict(j=j,arm=arm,at=k,**s,actions=[])
                    turns[turn]['actions'].append(action)
                for v in turns.values():
                    v['actions']=' '.join(v['actions']);beats.append(v)
                h=next((v[-1]for v in y['log']if v[-1].get('resource',{}).get('status')=='changed'),None)
                p=h['resource']if h else {}
                old=new=test=val=proposed=gate=0
                if h:
                    assert y['tape'][:p['at']]==ref['tape'][:p['at']]
                    old=' '.join(seq[k]['menu'][ref['tape'][k]]for k in range(p['at'],p['at']+1))
                    new=seq[p['at']]['menu'][y['tape'][p['at']]]
                    idx=p['indices'].index(p['actual'])
                    v=next(v for v in values if v['arm']==arm and int(v['j'])==j)
                    test=mean(p['test'][1])-mean(p['test'][0])
                    proposed=mean(p['rolls'][idx])-mean(p['rolls'][0])
                    gate=p['outcome'][0];val=float(v['hp'])
                    assert int(v['actual'])==y['settled']-ref['settled']
                word=next((k for k,(a,b)in enumerate(zip(y['tape'],ref['tape']))if a!=b),None)
                summary.append(dict(j=j,m=arm,step=p.get('at'),first=word,prior=old,after=new,
                    proposed=proposed,test=test,gate=gate,rescore=val,hp=y['settled'],turns=len(turns),pay=y['paid'],
                    diff=y['settled']-ref['settled'],cost=y['whole']/1e6))
    for name,out in [('TRACES',records),('BEATS',beats),('SWITCH',summary)]:save(DOC/f'NATIVE-{name}.csv',out)
if __name__=='__main__':trace()
