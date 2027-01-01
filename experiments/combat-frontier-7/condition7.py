"""Descriptive trace for the same locked 24 follow-up probes. Hold the actual
physical world fixed too. After one action ask Fast for a new commitment, even
if a multi-action original policy would have kept executing its suffix."""
from hub7 import *
import pairs7,truth7
from f7_projector import launch,version
from play7 import run1
def run():
    plan=checkpins('FROZEN')
    guard(True)
    batch=pairs7.load('postPairs')
    assert len(batch)==24
    with closing(launch('cold7'))as e:
        for o,r,b in batch:
            assert len(o['words'])==2
            pulse('intervene')
            for j,one in enumerate(o['words']):
                assert len(one)==1
                offline=dict(audit_force=o['prefix']+one)
                run1(e,r,b,'Fast',plan['versions']['Fast'],W/'alternate7'/str(j)/('%03d.gz'%o['index']),offline)
        log(H/'jobs/identical7.json',dict(active=e.identity(),time=pulse('identical7')))
def proof():
    setup();guard(True)
    pairs=pairs7.load('postPairs')
    table7=[];stats=Counter()
    with closing(pv.Verify())as host:
        for o,r,b in pairs:
            e=entry(r,host.probe)
            assert b==e['prefix']
            same=[];results=[];suffix=[];other=[]
            for j,one in enumerate(o['words']):
                short=str(j)+'/'+('%03d.gz'%o['index'])
                z=get(W/'alternate7'/short)
                assert z['case']==r and z['b']==b and z['offline']==dict(audit_force=o['prefix']+one)
                frames=truth7.cold(host,e,b,z)
                log(W/'verifiedAlternate7'/short,frames)
                stats.update(truth7.validate_native(z,frames))
                u=frames['native']
                same.append(u['settled'])
                orig=get(W/'final'/o['tags'][j]/(r['id']+'.gz'))
                tape,hp,win,end=truth7.lens(orig)
                assert u['tape'][:o['j']+1]==tape[:o['j']+1]
                results.append(hp)
                first=next((i for i,(x,y)in enumerate(zip(u['tape'],tape))if x!=y),None)
                if first is None:assert u['tape']==tape and hp==u['settled']
                suffix.append(first if first is not None else'')
                other.append(u['drink'])
            assert results[1]-results[0]==o['realized']
            table7.append(dict(index=o['index'],id=r['id'],step=o['j'],baseline=o['tags'][0],arm=o['tags'][1],
               before=results[0],after=results[1],oldIfReset=same[0],newIfReset=same[1],firstGap=same[1]-same[0],
               oldChangedAt=suffix[0],newChangedAt=suffix[1],oldDrinkReset=other[0],newDrinkReset=other[1]))
            pulse('proofAlternate7')
    log(H/'jobs/proofAlternate7.json',dict(count=len(table7)*2,total=stats))
    table('ORIGINAL_ACTION',table7)
if __name__=='__main__':dict(run=run,proof=proof)[sys.argv[1]]()
