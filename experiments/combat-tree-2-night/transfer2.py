"""Preregistered, forward-only test within authorized DEV. No changes to candidate on these results."""
from crown import *
from clust2 import write,timing
import fieldtest2 as physical2

SALT='TREE2/transfer/continuous'
F='transfer'
POL='v30'
K=32
LEGACY=['G1','W0','D1']
LIVE='PrGMAESR'
def contestants():
    return dict(E24=limb(24),E58=limb(58),E100=limb(),Rotate=limb(50,m=46))
def livegrid():
    c=contestants()
    return {k:c[a]for k,a in zip('ESR',['E100','E58','Rotate'])}
def roots():return get('panel.gz')['items']
def group():
    rows=roots()
    return [r for i,r in enumerate(rows)if sum(x['room']==r['room']for x in rows[:i])<{'Normal':48,'Weak':12}[r['room']]]
def spec():
    source=get('panel.gz');rows=roots()
    assert get('autumn/selection.json')['arm']=='E58'
    assert len(rows)==178 and len({r['donor']for r in rows})==178 and len(group())==60
    assert {r['donor']for r in rows}.isdisjoint(set(source['taken']))
    assert all(not r['state'][124]for r in rows)
    assert all(k not in [r['rank']for r in rows]for k in ('5786','24978','24986'))
    return dict(arms={k:asdict(c)for k,c in contestants().items()},legacy=LEGACY,salt=SALT,n=K,
       draw=len(source['draw']),drops=source['drops'],panel=pin(OUT/'panel.gz'),keys=[[r['rank'],r['key']]for r in rows],
       program={n:pin(HOME/(n+'.py'))for n in ['transfer2','fieldtest2','laps','clust2','reticket','orchard']},
       binary={str(k):pin(executable(k))for k in [POL,'v32',OLD,Z/'shareTree']},model=verify_weight('G1'),
       previous=pin(OUT/'autumn/selection.json'),dev=pin(OUT/'autumn/lock.json'),
       native=dict(order=LIVE,grid={k:asdict(c)for k,c in livegrid().items()},ids=[r['rank']for r in group()],
         rule='first 48 Normal and 12 Weak panel order. One natural shift. P and old r via paired host; single worker with repeat triggers. Max all valid trials.'),
       major='Normal paired paid HP D1 minus E58. Lower is better. Other arms, Weak and native only descriptive. Stratified DEV, no selection after transfer.',
       reference='Rotate 50k interpolated from second historical hold. Solo shift 0 rotates through seven. Batch 1..31 not for timing.',
       tails='Distinct first commits of D1 E58 E100 Rotate, G1 and E58 shared continuations. Same 32 tickets, skip identical. No oracle in planning.',
       exclusions='Fixed nonalias no-life transfer, no replacement. Archive exceptions. Report unsupported or nonsolutions, retain common pairs only. On resource interruption resume same files. If truncated, use complete prefix of 16 or 8 conditions across cohort.')
def lock():
    keep('transfer.json',spec())
    print(pin(OUT/'transfer.json'),Counter(r['room']for r in roots()),Counter(r['room']for r in group()))
def play(kind='solo'):
    lock()
    assert kind in ('solo','batch','live')
    if kind=='live':
        physical2.experiment('oldmatch',POL,group(),LIVE,livegrid(),False,receipt=pin(OUT/'transfer.json'))
        return
    j,n,w=(0,1,1)if kind=='solo'else (1,K-1,7)
    collect(F+'/'+kind,POL,contestants(),roots(),n,w,SALT,LEGACY,skip=j,preheat=oldrows()['5777'])
def solo():
    data=[]
    for room in ['Normal','Weak']:
        for a,x in join(F+'/solo',room=room).items():
            data.append(dict(room=room,arm=a,n=len(x),**timing(x)))
            print(room,a,len(x),round(fmean(z['paid']for z in x),2),round(data[-1]['ms'],2),data[-1]['slow'])
    table('TRANSFER-SOLO.csv',data)
def combined():
    lock()
    donors={r['rank']:r['donor']for r in roots()}
    z=write(F+'/solo',donors,['D1','E58','E100'],'TRANSFER',extra=[F+'/batch'])
    assert all(q['pairs']==q['inputs']*K for q in z)
    save(F+'/finish.json',dict(receipt=pin(OUT/'transfer.json'),summary=pin(DOC/'TRANSFER.csv')))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
