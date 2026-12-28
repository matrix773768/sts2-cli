"""Read the fixed P evidence backwards from disk. This process does not load a policy."""
from reference1 import locked,record_failure
from restore1 import *
import ebscore
class Observe:
    def __init__(self,probe):
        self.probe=probe
    def __call__(self,**kw):
        self.last=self.probe(**kw)
        return self.last
def independent_terminal(v,frames,r):
    assert frames[0]==r['frame']and len(frames)==v['actions']+1
    hp=frames[-1]['settled']
    assert hp==v['settled'] and (hp>0)==v['won'] and hp>=0
    assert v['projection']==[frame_hash(f)for f in frames]
    cost=[];potions=Counter()
    for i,action in enumerate(v['tape']):
        current,after=frames[i:i+2]
        assert 0<=action<len(current['menu']) and action==after['index']
        text=current['detail'][action]
        if text[:11]=='DrinkPotion':potions['drink']+=1
        if text[:13]=='DiscardPotion':potions['discard']+=1
        cost.append(sum(u-vv for u,vv in after['paid']if u>vv))
    assert v['fees']==cost and v['paid']==sum(cost)
    assert v['drink']==potions['drink'] and v['discard']==potions['discard']
    full=v['native'];proof=full['proof']
    assert full['verified']=='FULL'and full['status']in ('BattleVictory','Death','Boss1Clear')
    assert v['won']==(full['status']!='Death')
    assert full['cap']==192 and full['counts'][0]==0 and all(0<=x<=192 for x in full['budget'])
    assert v['search']==sum(full['budget'])and v['whole']>0 and v['proof_time']>0
    assert v['proof']==sha(orjson.dumps(proof)) and proof['actual'] and proof['outside']
    p=r['prefix'];offset=full['offset'];assert offset==len(p['prefix'])
    assert proof['boundary']['death']==(hp==0)
    assert proof['trace']['settlements'][-1]==[offset+v['actions']-1,hp]
    assert proof['trace']['entries'][-1]==[offset,p['floor'],p['enc'],p['room'],p['boss'],p['entry']]
    assert [a[1]for a in full['actions']]==v['tape']
    assert [a for a in proof['trace']['actions']if a[0]>=offset]==[[i+offset,j]for i,j,_ in full['actions']]
    assert full['first']['board']['hp']==frames[0]['board']['hp']and full['first']['deck']==frames[0]['deck']
def cold():
    ac,g,h,m,pin=locked()
    refs=get('reference.json');codes(refs['pins']);assert refs['manifest']==pin
    assert set(refs['files'])=={r['slot']for r in m['rows']}
    start=time.perf_counter();receipts=[];times=[];ready=load_locked(pin)
    with closing(g.Probe('g3'))as new:
        obs=Observe(new)
        for i,row in enumerate(reversed(m['rows'])):
            guard()
            try:
                t=time.perf_counter_ns()
                receipt=native.checked_receipt(h,obs,row,m,pin)
                assert receipt['receipt']==refs['files'][row['slot']]
                v=read(native.baseline_file(row['slot']))['result']
                rec=trusted_entry(ready,row['slot'])
                independent_terminal(v,obs.last,rec)
                times.append(time.perf_counter_ns()-t)
                receipts.append(receipt)
            except Exception:
                record_failure('cold',i)
                raise
            if i in (0,7)or (i+1)%96==0:print('cold',i+1,round(time.perf_counter()-start,2),flush=True)
    receipts.reverse()
    result=ebscore.bind(receipts,m,pin)
    writeout('P.csv',csvbytes(receipts))
    writeout('P-summary.json',ebscore.summary(result))
    writeout('cold.json',dict(at=now(),order='reverse slot order',n=len(receipts),elapsed_s=time.perf_counter()-start,
                 times_ns=times,manifest=pin,P=digest(OUT/'P.csv'),summary=digest(OUT/'P-summary.json'),pins=codepins()))
if __name__=='__main__':cold()
