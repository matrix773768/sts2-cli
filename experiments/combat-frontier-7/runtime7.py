"""Post-lock, read-only status and mechanism audit on both deployment orders.
No selectors or native host are loaded. Does not choose an improved action stream."""
from recount7 import *
from collections import Counter
def inspect(x,p):
    name=x['mode'];z=x['result'];w=z['world'];receipt=z['result'];cfg=x['cfg']
    assert all(cfg[k]==v for k,v in p['versions'][name].items())
    assert not x.get('offline')and not receipt['outside_fallbacks']and not receipt['invalid']
    assert not w['act2_fallbacks']and not w['unsupported']
    assert w['status']in ('Death','BattleVictory','Boss1Clear','Boss2Clear')
    foot=0;missing=0;t=Counter()
    assert len(w['settled'])==1
    t.update(fights=1,wins=int(w['settled'][0]['win']),life=w['settled'][0]['hp'],moves=w['steps'])
    for l in w['search_log']:
        j=l['step'];q=l.get('f6',l['f5'])
        assert j==foot and ('f6'in l)==(name!='C')
        path=q['commit'];foot+=len(path)
        assert len(path)>0 and w['tape'][j:foot]==path and l['legal']>0
        fallback=not any(k in l for k in ('chosen','chance_override','first_override'))
        missing+=fallback
        t.update(roots=1,fallbackName=fallback,compatCommit=int(path==l['f5']['commit']),
                noComplete=l['count']==0,complete=l['count'],attempts=l['stats']['steps'],
                full=int(l['stats']['steps']==cfg['limit']),options=q.get('offers',0),pending=int(l['pending_root']))
        if q.get('pick',0):
            assert path!=l['f5']['commit']
            t.update(edit=1,freeEdit=l['legal']>1,editNoComplete=l['count']==0,editFallbackName=fallback)
        r=q.get('result7',{});stages=r.get('steps',[])
        if not stages:continue
        t['priced']+=1
        t['earlyWin']+=int(r.get('reason')=='win')
        t['forecast']+=int(bool(r.get('windows')))
        t['skipped']+=int(bool(r.get('interrupted')))
        t['withTerminal']+=int(len(stages)>=2)
        for s in stages:
            job=s['job']
            t.update(ticketRows=len(job['keys']),leaves=s['cCount'],probes=len(job['keys'])*len(job['indices']),simsteps=s['n'])
            for col in s['evidence']:
                t['cap']+=sum('error'in y for y in col)
                t['settled']+=sum(y.get('hp')is not None for y in col)
                t['afterC']+=sum(y.get('hp')is not None and 'c_hp'in y for y in col)
            if 'transport'in s:
                n,m=s['transport'];t.update(wire=n,boards=m)
        if len(stages)>2:
            t['check']+=1
            t['changed']+=int(r['base']!=q['pick'])
            t['return']+=int(r['base']!=0 and q['pick']==0)
            t['promote']+=int(r['base']==0 and q['pick']!=0)
            t['rerank']+=int(r['base']!=q['pick']and r['base']!=0 and q['pick']!=0)
            t['slots']+=len(r['focus'])
            t['pool']+=sum(v is not None for v in r['prior'])
            t['dropped']+=int(r['base']not in r['focus'])
    assert foot==len(w['tape']) and missing==receipt['actor_fallback']
    return t
def scope(plan,second):
    ids='safety'if second else'locked'
    runs=plan['moreRuns'if second else'rounds']
    names=plan['otherArms'if second else'arms']
    acc=defaultdict(Counter)
    for j,(r,b)in enumerate(get(H/(ids+'.gz'))):
        key=r['id']
        for m in names:
            for n,label in enumerate(runs):
                x=get(W/label/m/(key+'.gz'))
                assert x['case']==r and x['b']==b and x['mode']==m and not x.get('offline')
                if m in ('P','T'):
                    assert x['cfg']==(plan['p']if m=='P'else get(H.parents[1]/'combat-tree-10/run01/freeze.json')['cfg'])
                    continue
                stats=inspect(x,plan)
                if n:assert stats==first
                else:
                    first=stats
                    for cell in (r['cell'],'hard'if r['cell']in CELLS else'regular','all'):
                        acc[m,cell].update(stats)
        if not j%60:print(ids,j,flush=True)
    return [dict(group=ids,arm=m,cell=c,**v)for (m,c),v in acc.items()]
def main():
    from scores7 import table
    plan=get(D/'FROZEN.json')['plan']
    a=scope(plan,False)+scope(plan,True)
    keys=list(dict.fromkeys(k for r in a for k in r))
    table('ACTIVITY',[{k:r.get(k,0)for k in keys}for r in a])
    for row in a:
        if row['cell']=='all'and row['arm']in ('Fast','Plan','N','C','Gap','Uniform'):
            print(row['arm'],*[row.get(k,0)for k in ['roots','fallbackName','edit','check','changed','cap','forecast','skipped']])
if __name__=='__main__':main()
