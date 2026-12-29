"""Locate the first physical divergence after accepting the final version."""
from tables10 import *
def describe(f,j):
    b=f['board']
    import re
    s=f['detail'][j]
    if 'PlayCard' in s:
        h=int(re.search(r'hand_idx: (\d+)',s).group(1))
        c=b['hand'][h]
        return f"{c['kind']}+{c['level']} / {s}"
    if 'DrinkPotion' in s:
        h=int(re.search(r'potion_slot: (\d+)',s).group(1))
        # Combat legal_actions enumerates held potions. The belt positions
        # on the display may contain holes after a previous use.
        return b['potions'][h]+' / '+s
    return s
def differences(panel,it,probe,bun):
    s=it['slot']
    a=get(f'audit/{panel}/{s}.gz')
    if a['arms']['T']['status']!='FULL' or a['arms']['T']['won']==a['arms']['P']['won']:return
    t,p0=[panelrow(it,panel,k)[0]['result']for k in 'TP']
    i=next(j for j,(k,v) in enumerate(zip(t['tape'],p0['tape']))if k!=v)
    assert t['projection'][:i+1]==p0['projection'][:i+1]
    req=hdr(source(it,probe,bun)['prefix'])
    f=probe(**req,init=True,actions=t['tape'][:i])[-1]
    assert pv.g.sha(pv.g.raw(f))==t['projection'][i]
    root=next((q for q in reversed(t.get('log',[]))if q[0]<=i),None)
    v=root[-1] if root else {}
    g=v.get('test')
    ty='v30' if not root else 'reprice' if v.get('best') else v.get('skip','retain')
    return dict(group=panel,slot=s,enc=a['enc'],step=i,turn=f['board']['turn'],hp=f['board']['hp'],energy=f['board']['energy'],
        P=describe(f,p0['tape'][i]),T=describe(f,t['tape'][i]),before=p0['settled'],after=t['settled'],method_at_root=ty,
        samples=len(g[0])if g else '',proposal_wins=sum(h>0 for h in g[0])if g else '',proposal_hp=round(mean(g[0]),4)if g and g[0]else '',
        contender_wins=sum(h>0 for h in g[1])if g else '',contender_hp=round(mean(g[1]),4)if g and g[1]else '',
        confirm_net=round(v['teststat'][-1],5)if v.get('teststat')else '')
def main():
    bun=p.bundle();rs=[]
    with closing(pv.g.Probe('g3'))as probe:
        for k,it in entries('both'):
            z=differences(k,it,probe,bun)
            if z:rs.append(z)
    info('flips',len(rs),Counter(x['method_at_root']for x in rs))
    export('FLIPS.csv',rs)
if __name__=='__main__':main()
