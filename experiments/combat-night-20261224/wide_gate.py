"""Reserve the next public arm from metadata only. Predeclared consequence of the draw pilot.
One offline decision per public root. Decision and CPU estimands over all roots, no new natural play.
"""
from nbase import *
from ncp import csvtext
import math
YARD=T/'deeper'
CH=T/'chance'
HEAD='N2816m28'
def enroll(n='4096',trials='24'):
    assert int(n)in (2048,4096) and int(trials)in(16,24,32)
    assert not (T/'roots/more14').exists()
    import csv
    panel=T/'pool/b2/bound-v12/bound-32768.csv'
    with panel.open(encoding='utf-8-sig')as f:rows=list(csv.DictReader(f))[1024+8192:1024+8192+int(n)]
    assert len(rows)==int(n)
    assert set(Counter(v['act']+v['room']for v in rows).values())=={int(n)//8}
    assert len({(v['world_key'],v['j'])for v in rows})==int(n)
    spec=dict(at=now(),k=8,primary=2,gate='first available immediate unknown card reveal in fast Width, full chosen C, no immediate win, no P trigger',
       intervention='Plan both paths on two common samples, use score after second C, switch only if gain > 1.0, missing or tie keeps Width. Keep base outside trigger. K=1,4,8 are cost sensitivity. No policy training.',
       price='Meter the complete decision of accelerated Width on EVERY root including cold prefix. Add observed paired side CPU, trigger-only check and small scalar choice overhead; exclude audit, other arms and hypothetical validation. Aggregate reference is W cost over all positions, not W cost on triggered positions alone. No online identity, per-root deadline or proven wall speed claim.',
       response='Additional HP saved at single intervention per eligible decision vs Width on the same eligible roots with same P continuation. All other positions identically unchanged. Unconditional point on equal cells, donor intervals. No estimate of P vs W HP outside trigger.',
       domain='post hoc new public fixed-panel development slice. Trigger and dose locked after dplay. Shared ancestors allowed, disjoint battle positions. Never called on original held-out comparison.',
       source=fh(panel),ids=sig(rows),role='extra8192',count=int(n),workers=12,engine=fh(T/'build/n12/night.exe'),
       data='more14',arm=HEAD,plans='dwide',test=int(trials),frozen={v:fh(H/v)for v in ['wide_gate.py','deeper.py','deep_prove.py','deep_choice.py','deep_eval.py','nchance.py']},
       context=fh(CH/'dplay/physical.json'))
    print(put(YARD/'registered-wide.json',spec),len(rows))
def choose(x):
    i=x['chosen']
    if i is None or x['outcomes'][i][1]!='C':return None,'no-C'
    if any(t[1]=='win'for t in x['outcomes']):return None,'win'
    for j,y in enumerate(x['reveals']):
        if len(y[0])==1 and y[1]=='unknown_draw'and y[3]=='card':
            return j,'go'
    return None,'no-draw'
def path(chain,name):
    slot=chain['chosen']
    if slot is None:return dict(path=[chain['lead']],witness=dict(kind='single',origin=name,index=None,table='lead'))
    t=chain['outcomes'][slot]
    return dict(path=t[0],witness=dict(kind=t[1],origin=name,index=slot,table='outcomes'))
def locked():
    bind=read(YARD/'registered-wide.json')
    assert all(fh(H/k)==h for k,h in bind['frozen'].items())
    return bind
def roster():
    import nchance as nc, csv
    spec=locked()
    z=spec['data'];f=T/'roots'/z
    done=read(f/'done.gz');con=read(f/'lock.json');src=read(f/'roster.gz')
    assert fh(f/'done.gz')==read(f/'main/second.gz')['proof']==read(f/'exact.json')['ledger']
    assert con['roster']==fh(f/'roster.gz')and fh(f/'lock.json')==done['lock']
    assert con['source']==spec['role']and con['size']==spec['count']==len(src)
    assert con['build']=='n12'and spec['engine']==fh(T/'build/n12/night.exe')
    panel=T/'pool/b2/bound-v12/bound-32768.csv'
    assert fh(panel)==spec['source']
    with panel.open(encoding='utf-8-sig')as h:rows=list(csv.DictReader(h))[9216:9216+len(src)]
    assert spec['ids']==sig(rows)
    held={r[3] for r in read(T/'roles.gz')['late_roots_only']}
    report=Counter();out=[];price=[];masks=Counter()
    for i,(v,r)in enumerate(zip(src,rows,strict=True)):
        assert v['master']==r['world_key']and v['master'] not in held and v['binding']==r['entry_key']
        p=nc.stream(f,i);assert fh(p)==done['files'][str(i)][0]
        q=read(p);assert q['ticket']==sig(v)and q['id']==i and q['force']is not None
        arm=q['data'][HEAD]
        # Time only reading the actual candidate record, not reading the file or verifying the manifest.
        start=time.perf_counter_ns();j,why=choose(arm);took=time.perf_counter_ns()-start
        report[why]+=1
        width=q['data']['W']
        assert nc.essentials(arm)==nc.essentials(width)
        price.append(dict(i=i,master=v['master'],cell=v['cell'],cause=why,check_ns=took,
                        width=width['bill']['strategy'],p=q['data']['P']['bill']['strategy'],fast=arm['bill']['strategy']))
        if j is None:continue
        b,force=nc.restore(v);assert force==q['force'] and nc.locator(b)==q['locator']
        picked=path(arm,HEAD);other=path(q['data']['P'],'P')
        draw=arm['reveals'][j]
        assert draw[0][0]!=picked['path'][0]
        paths={'P':other,'W':picked,'draw':dict(path=draw[0],witness=dict(kind='unknown_draw',origin=HEAD,index=j,table='reveals',card=draw[4]))}
        masks[other['witness']['kind']]+=1
        # Baseline P is read back for interpretation only. It cannot trigger or consume D2.
        out.append(dict(root=z,i=i,row=dict(v,seed=b['seed']),pub=q['pub'],force=force,paths=paths,raw_hash=fh(p),
            role='width_gate',saturated=q['data']['P']['stats']['budget_frontiers']>0,w_access=True,protected=True,w_protected=False))
    assert out
    rec=sorted(out,key=lambda x:sig(['D2/order',x['row']['master'],x['row']['j'],x['force']]))
    ticket=put(CH/'frozen/plans_dwide.gz',rec)
    memo=put(YARD/'wide-costs.gz',price)
    print(put(YARD/'dwide-roster.json',dict(id='dwide',at=now(),sources={z:fh(f/'main/second.gz')},counts=report,
       role='width-only activation; primary k2',k=spec['k'],evaluation=spec['test'],reference=HEAD,eligible=len(rec),
       roster=ticket,source=fh(YARD/'registered-wide.json'),cost=memo,role_of_P='diagnostic only; disabled for extra plans')),report,masks)
def control(op,*args):
    assert op in ('enroll','roster')
    globals()[op](*args)
if __name__=='__main__':control(*sys.argv[1:])
