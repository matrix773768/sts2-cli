"""A second historical DEV slice used only after initial engineering."""
from crown import *
from clust2 import write,timing
def armament():
    return {**{f'E{b}':limb(b)for b in [24,58,100,240]},
        'Rotate':limb(m=46),'Guide':limb(m=45),'OldMenu':limb(m=47),'NoInner':limb(m=25),
        'Stop2':limb(d=2),'Wide':limb(100,48,0,1,10),'Fresh':limb(100,40,0)}
def lock():
    tune=rootset();hold=rootset('hold');grid=armament()
    assert len(set(r['donor']for r in tune+hold))==86
    assert all(not r['state'][124]for r in hold)
    keep('autumn/lock.json',dict(tag=TAG,model=verify_weight('G1'),build=pin(executable(TAG)),program=pin(HOME/'autumn.py'),
        rows=[[r['rank'],r['room'],r['key']]for r in hold],origin=pin(OUT/DEV),
        arms={k:asdict(c)for k,c in grid.items()},old=OLDLIVE,salt='TREE2/second/historical',
        n=16,solo=1,pick='E58 preferred on cost. If E100 saves over 0.12 HP more per Normal and passed pilot P, prefer E100. Always report both.',
        comparison='primary against D1, efficiency vs Rotate, plus E24 E240 scale. Weak separate.',
        failures='record and retain; compare supported pairs only, no rank replacement, no omitted outcomes within a completed estimate.',
        pilot=pin(OUT/'range4/lock.json'),heat=pin(OUT/'park/lock.json')))
def execute(kind='solo'):
    lock();spec=get('autumn/lock.json');a=spec['solo']
    start,n,w=(0,a,1) if kind=='solo'else(a,spec['n']-a,7)
    assert kind in ('solo','batch')
    collect('autumn/'+kind,TAG,armament(),rootset('hold'),n,w,spec['salt'],spec['old'],skip=start,preheat=oldrows()['5777'])
def combined():
    donor={r['rank']:r['donor']for r in rootset('hold')}
    s=write('autumn/solo',donor,['D1','E58','E100'],'AUTUMN',extra=['autumn/batch'])
    data=[]
    for room in ['Normal','Weak']:
        for a,x in join('autumn/solo',room=room).items():
            data.append(dict(room=room,arm=a,n=len(x),**timing(x)))
    table('AUTUMN-SOLO.csv',data)
    def rec(a):
        v=next(x for x in s if x['arm']==a and x['room']=='Normal'and x['reference']=='D1')
        return v['b']
    pick='E100'if rec('E58')-rec('E100')>.12 else 'E58'
    save('autumn/selection.json',dict(arm=pick,prices=[rec('E58'),rec('E100')],input=pin(DOC/'AUTUMN.csv')))
    print('choice',pick)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
