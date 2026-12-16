"""Re-read the RP4 diagnostic FULL evidence. No model choice is made on these cases."""
from rp_carry7 import *
from rp_export7 import put,OUT,write_csv
from inference7 import evaluator,torch
from rp_lab import bind_end
from rp_chain import resources
from statistics import fmean
from collections import defaultdict
import numpy as np

def inspect_case(c,k):
    n=c['source']['index']
    f=HOME/'single'/str(n)/f'{k}.json.gz'
    block=fast(f)
    assert block['source']==c['source'] and block['k']==k
    u=c['problem']
    r=[]
    for h,x in zip(c['hp'],block['rows'],strict=True):
        q,a=makeq(u,[],TEST,h,'hp-only7',k)
        l=audit(u,[],q,a,x['proof'],x['offers'])
        assert l==x['label'] and l['start']==h
        y=x['proof']['entry']
        z=block['rows'][0]['proof']['entry']
        assert dict(y['entered'],hp=z['entered']['hp'])==z['entered'] and y['rp7']==z['rp7']
        assert y['entered']['potions']==[v for v in u['start']['potions'] if v=='FairyInABottle']
        r.append(dict(case=n,k=k,**l,play=x['play'],verify=x['verify'],resource=resources(y['entered'])))
    assert len({(v['key'],v['actor']) for v in r})==1
    return dict(ref=pin(f),rows=r)

def examine(c,k):
    n=c['source']['index']
    loc=HOME/'chains'/str(n)/str(k)
    def one(restore):
        f=loc/('filled.json.gz' if restore else 'natural.json.gz')
        v=fast(f)
        assert v['origin']==c['source']['ref'] and v['restore']==restore
        assert (v['tag'],v['index'],v['seed'])==(TAG,k,c['problem']['seed'])
        d=validate_chain(v)
        w=d['world']
        assert d['finish_guard']==verify_finish(w)
        pr=d['proof']
        assert bind_end(w,pr['boundary'],pr['extra'])==pr['stages']
        actual=pr['actual']
        assert actual['hash']==w['hash'] and actual['world']==d['seed']
        assert actual['settlements']==[[f['actions'][-1][0],f['hp']] for f in w['settled']]
        assert actual['actions']==[[a[0],a[1]] for f in w['settled'] for a in f['actions']]
        assert actual['entries']==[[f['entry_step'],f['floor'],f['enc'],f['room'],f['boss'],f['entry']] for f in w['settled']]
        assert point(w)['ov_pre']==c['problem']['start']
        for b in v['bouts']:
            m=b['mark']
            pre=next(t['ov_pre'] for t in w['rows'] if t['step']==m['step']-1)
            assert resources(pre)==b['before']
            assert resources(next(t['entry'] for t in w['ov_fights'] if t['step']==m['step']))==b['entry']
        assert v['win']==(w['status']=='Victory')
        return v,d
    x,a=one(False)
    y=None
    if x['bouts'][0]['mark']['won']:
        y,b=one(True)
        pair(x,y,a,b)
    else:assert not (loc/'filled.json.gz').exists()
    return dict(case=n,k=k,natural=x,filled=y)

def readout(hp,chains,cap,controls,ev):
    rows=[]
    for c in controls:
        n=c['source']['index']
        u=c['problem']
        points=[t for b in hp for t in b['rows'] if t['case']==n]
        test=[v for v in chains if v['case']==n]
        for h in c['hp']:
            o=ev.evaluate(u['start'],{'hp':h},[TEST])[TEST]
            for limit in sorted({8,cap}):
                v=[t for t in points if t['start']==h and t['k']<limit]
                assert len(v)==limit
                end=fmean(t['net'] for t in v)
                p=fmean(1-t['won'] for t in v)
                rows.append(dict(case=n,h=h,limit=limit,opened_min=min(t['opened'] for t in v),opened_max=max(t['opened'] for t in v),
                    wins=sum(t['won'] for t in v),dead_stages=[sum(t['stage']==j for t in v) for j in range(3)],
                    net=end,death=p,z=fmean(t['z'] for t in v),pred_net=o['mean'],pred_death=o['death'],
                    pred_z=o['progress'],error_hp=o['mean']-end,error_p=o['death']-p))
    return rows

def rollup(chains):
    output=[]
    for n in IDS:
        a=[v for v in chains if v['case']==n]
        assert len(a)==32
        b=[v for v in a if v['filled'] is not None]
        diffs=Counter()
        rows=[]
        for v in b:
            x,y=[v[t]['bouts'][1] for t in ['natural','filled']]
            first=v['natural']['bouts'][0]
            left=first['before']
            after=x['before']
            for key,old,new in zip([t[0] for t in left['native_counters']],left['native_counters'],after['native_counters'],strict=True):
                assert old[0]==new[0]
                if old!=new:diffs[key]+=1
            m,z=x['mark'],y['mark']
            # The intervention sets pre-opening HP. A later opening trigger may spend HP.
            assert m['hp']>0 and 0<z['hp']<=z['cap'] and y['entry']['hp']==z['cap']
            rows.append(dict(case=n,k=v['k'],prior=after['hp'],cap=z['cap'],hp=m['hp'],opened_full=z['hp'],natural=m['won'],full=z['won'],
                stage=m['stage'],stage_full=z['stage'],net=after['hp']-m['end'],full_net=z['cap']-z['end'],
                z=m['z'],z_full=z['z'],belt_before=left['potions'],belt_after=after['potions'],
                drink=first['drink'],discard=first['discard'],second_drink=x['drink'],second_full_drink=y['drink'],
                before=left['native_counters'],after=after['native_counters']))
        output.append(dict(case=n,chains=len(a),queen=len(b),natural=sum(int(v['natural']) for v in rows),
            filled=sum(int(v['full']) for v in rows),rescued=sum(v['full'] and not v['natural'] for v in rows),
            worsened=sum(v['natural'] and not v['full'] for v in rows),counter_changes=dict(diffs),rows=rows))
    return output

def collect():
    gate(500000000)
    torch.set_num_threads(1)
    lock=fast(LOCK)
    controls=lock['controls']
    dose=lock['extend']
    hp=[]
    chains=[]
    for c in controls:
        hp.extend(inspect_case(c,k) for k in range(dose))
        chains.extend(examine(c,k) for k in range(lock['chains']))
        print('replayed',c['source']['index'],now(),flush=True)
    result=readout(hp,chains,dose,controls,evaluator())
    summary=rollup(chains)
    put(OUT/'inheritance.json.gz',dict(plan=lock,hp=hp,chains=chains,summary=summary))
    write_csv(OUT/'hp_control.csv',result)
    write_csv(OUT/'queen_pairs.csv',[v for s in summary for v in s['rows']])
    write_csv(OUT/'queen.csv',[{k:v for k,v in s.items() if k!='rows'} for s in summary])
    print('complete',sum(len(x['rows']) for x in hp),len(chains),sum(s['queen'] for s in summary),flush=True)

if __name__=='__main__':collect()
