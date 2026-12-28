"""After South development. Public opening dispatch. Ledger lookup reserved for offline verification."""
from scatplay import *
import coastprice
@lru_cache(1)
def catalogue():
    p={}
    for track in 'strata57 curve59 curve60b curve61 skill55c jade2 rapids3 hello4'.split():
        plan=get(track+'/plan.json')
        assert plan['arms'].split(',')==list(lineup('Elite'))
        for k in plan['keys'].split(','):
            assert k not in p
            p[k]=track
    assert len(p)==15
    return p
def route(f):
    c=set(names(f))
    if 'HelloWorldCard'in c:return 'h2'
    if {'AggressionCard','InfernalBlade','ExpectAFight'}<=c:return 'w6'
    if {'ExpectAFight','FlameBarrierCard','Pillage','Inflame'}<=c and len(c)>=16:return 'w5'
    if 'Jackpot'in c:return 'w4'
    return 'v55c'
def current(f):
    assert route(f)=='v55c'
    c=set(names(f))
    if 'TrickShot'in c:return require59(f)
    if 'Distraction'in c:return admit55(f)
    return prepare(f)
def allrows():
    fam=fresh(AREA)
    assert not get('south/lock.json')['quarantine']
    for k in get('south/lock.json')['keys']:
        r=fam[k]
        for a in lineup(r['prefix']['room']):
            src=catalogue().get(k,'south')
            v=get(src+'/'+k+'-'+a+'.gz')
            assert v['ok'] and v['arm']==a and v['cfg']==vars(lineup(r['prefix']['room'])[a])
            assert route(r['frame'])=='v55c'or route(r['frame'])==v['build']
            yield k,r,a,src,v
def subset():
    for k,r,a,src,v in allrows():
        if src!='south'and route(r['frame'])=='v55c':yield k,r,a,src,v
def reprice(dst='proof63',label='COAST-PLUS'):
    ready()
    coastprice.check('v55c',dst,label,current,subset)
def summary():
    import csv
    old='SOUTH-COLD'
    checks={};vec=[];sumrows=[]
    for file in 'SOUTH-COLD STRATA-CHECK ARCING ARCING3 ARCING4 SKILL-C JADE RAPIDS-CHECK HELLO'.split():
        with (DOC/(file+'.csv')).open(encoding='utf8')as f:
            for row in csv.DictReader(f):
                checks[(row['key'],row['arm'])]=(file,row)
    seen=set()
    for k,r,a,src,v in allrows():
        label,q=checks[(k,a)]
        assert (src=='south')==(label==old)
        assert int(q['paid'])==v['paid']and bool(int(q['wins']))==v['won']
        assert int(q['decisions'])==len(v['calls']) and int(q['commands'])==len(v['steps'])
        tag=route(r['frame'])
        if tag=='v55c':
            p=get(('proof62'if src=='south'else'proof63')+'/'+k+'-'+a+'.gz')
            assert p['tag']==pin(executable(tag))
            i=p['summary']
            assert i['source']==src and i['arm']==a and i['calls']==len(v['calls']) and not i['changed']
        else:assert tag==v['build']
        arms=[a]
        if k not in seen:arms.insert(0,'P');seen.add(k)
        for arm in arms:
            file,y=checks[(k,arm)]
            vec.append(dict(key=k,room=r['prefix']['room'],enc=r['prefix']['enc'],donor=k.split('_')[0],arm=arm,
                cold=file,src=src if arm==a else 'south',build=v['build']if arm==a else 'P',verified=tag if arm==a else 'P',
                commands=int(y['commands']),toolbox=int(y.get('toolbox',0)),decisions=int(y['decisions']),drink=int(y['drink']),paid=int(y['paid']),wins=int(y['wins'])))
    assert len(seen)==49 and len(vec)==245
    for room in ('Elite','Boss'):
        for arm in ('P','Leaf','Rotate','Tree','Press'):
            vs=[x for x in vec if x['room']==room and x['arm']==arm]
            item=dict(room=room,arm=arm,n=len(vs),**{k:sum(r[k]for r in vs)for k in 'wins drink decisions commands toolbox'.split()},
                      lost='|'.join(x['key']for x in vs if not x['wins']))
            print(item);sumrows.append(item)
    table('SOUTH-PLUS.csv',vec)
    table('SOUTH-CLOSED.csv',sumrows)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
