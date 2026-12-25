"""Independent DEEP tabulation. Checks played/charged switches against the two C observations.
Cost and decision stability use the planning side. Cross-fitting uses only held-back FULL keys,
inside each opportunity, as an expensive hindsight diagnostic. Never used in selection.
"""
from nbase import *
from ncp import csvtext
import math,csv,numpy as np
from statistics import fmean
def same(x,y):
    assert math.isclose(x,y,abs_tol=1e-8,rel_tol=1e-9),(x,y)
def trial(tag,proof):
    p=T/'deeper'/tag
    f=T/'chance'/tag
    ledger=read(p/'locked.json')
    assert ledger==proof['method'] and ledger['frozen']==fh(p/'decisions.gz')
    assert read(f/'physical.json')==proof['proof']and fh(f/'observations.gz')==proof['proof']['observations']
    assert fh(p/'replay/readback.gz')==ledger['keyproof']
    assert fh(p/'tables.gz')==proof['series']
    s=read(p/'tables.gz')
    details={(x['index'],x['arm'],x['dose'],x['rule']):x for x in s['detail']}
    assert len(details)==len(s['detail'])
    stats=Counter();bind={}
    for v in read(p/'decisions.gz'):
        key=v['i'],v['arm'],v['dose'];assert key not in bind
        bind[key]=v
    roots=read(f/'spec.gz')['roots'];cases=read(f/'observations.gz');plans=read(p/'done.gz')['files']
    book=read(T/'deeper'/(tag+'-roster.json'))
    assert len(roots)==book['eligible'] and book['k']==8
    income=[];timers=defaultdict(Counter);worldkeys=[];samples=set()
    for i,(r,board,item)in enumerate(zip(roots,cases,plans,strict=True)):
        assert item[0]==i and item[2]==fh(p/item[1]) and len(board)==book['evaluation']
        menu=read(p/item[1]);assert menu['ref']==sig(r)
        assert r['raw_hash']==fh(T/f"roots/{r['root']}/items/{r['i']//128:04d}/{r['i']}.gz")
        src=r['row'];world=src['master']
        worldkeys.append(world)
        for h in range(len(board)):
            key=int(sig(['COMBAT-PLAN-1','conditional','plans_'+tag,r['root'],r['i'],h])[:15],16)
            assert key not in samples
            samples.add(key)
        ok=[x for x in board if all(x)]
        assert ok
        amt=[fmean(z[j]['finish'] for z in ok) for j in range(3)]
        win=[fmean(z[j]['win'] for z in ok)for j in range(3)]
        cost=[fmean(z[j]['resource'] for z in ok)for j in range(3)]
        cells={(v['h'],v['j']):v for v in menu['rows']}
        adv=amt[2]-amt[0];src0=r['paths']['P']['witness'];src1=r['paths']['draw']['witness']
        visible=src1['hp']-src0['hp']if src1['kind']=='C'else None
        if visible is not None:
            margin=src0['score']-src1['score']
            assert ((r['role']=='trade'and abs(visible)>=2 and 0<margin<=2)or
                    (r['role']=='equal'and visible==0 and .05<=margin<=.5))
            for alias in ('P','draw'):
                for cell in menu['rows']:
                    if cell['j']==menu['points'][alias]and cell.get('leaves'):
                        assert cell['leaves'][0]['hp']==r['paths'][alias]['witness']['hp']
        a=[(v[0]['k'],v[2]['finish']-v[0]['finish'])for v in ok]
        two=[[x for k,x in a if k%2==b] for b in (0,1)]
        assert all(two)
        left,right=map(fmean,two)
        matched=(sum(two[0])*(right>0)+sum(two[1])*(left>0))/len(a)
        q=dict(tag=tag,role=r['role'],root=i,source=r['root'],original=r['i'],master=world,
           cell=src['cell'],enc=src['enc'],type=src1['kind'],name=src1.get('card'),pairs=len(ok),
           saturated=int(r['saturated']),visible_hp=visible,real_now=fmean(z[0]['now']-z[2]['now']for z in ok),
           real_next=fmean(z[0]['next']-z[2]['next']for z in ok),outcome=adv,net=win[2]-win[0],
           width=amt[1]-amt[0],w_turn=int(r['paths']['W']['path']!=r['paths']['P']['path']),
           first_unchanged=int(r['paths']['draw']['path'][0]==r['paths']['P']['path'][0]),
           same_bound=max(0.,adv),left=left,right=right,cross=matched,
           rescue=sum(z[2]['win']>z[0]['win'] for z in ok),lost=sum(z[2]['win']<z[0]['win'] for z in ok))
        for (pos,arm,dose),v in bind.items():
            if pos!=i:continue
            j=0 if arm=='P'else 1
            actor={'P':'P','W':book['reference'],'width':'W'}[arm]
            bill=menu['base'][actor]['paid']
            stream=[]
            for h in range(v['paid_k']):
                pair=[cells[h,menu['points'][o]] for o in [arm,'draw']]
                bill+=sum(x['paid']for x in pair)
                stream.append(pair)
            assert bill==v['paired_cpu']
            assert v['width_cpu']==menu['base']['W']['paid']
            good=all(y.get('score')for pair in stream for y in pair)
            expected=[fmean(y['score'][l]-x['score'][l]for x,y in stream)for l in [0,1]] if good and stream else None
            if expected:
                same(expected[0],v['one']);same(expected[1],v['two'])
            else:assert v['one']is None and v['two']is None
            for mode in (['base']if dose=='base'else ['D1','D2','zero']):
                line=details[pos,arm,dose,mode]
                changed=(int(expected[mode!='D1']>(0 if mode=='zero'else 1)) if expected else 0)
                assert line['changed']==changed
                result=2 if changed else j
                net=amt[result]-amt[0];same(line['hp'],net);same(line['vs_w'],net-q['width'])
                same(line['net'],win[result]-win[0]);same(line['saved'],cost[0]-cost[result])
                q0=timers[r['role'],arm,dose,mode]
                q0.update(n=1,ms=bill/1e6,hp=net,miss=max(amt)-amt[result],change=changed,
                          flips=int(v['choose1']!=v['choose2']),win=win[result]-win[0])
                stats.update(entries=1)
            if arm=='P' and dose in ('k1','k2','k4','k8','bill','calibrated'):
                q[dose+'_delta']=float(v['choose2']*adv)
                q[dose+'_cpu']=bill/1e6
                if dose=='k8':
                    q.update(first=v['one'],second=v['two'],changed=v['choose2'],d1=v['choose1']*adv,
                             flip=int(v['choose1']!=v['choose2']),extra=v['side_cpu']/1e6,
                             k8cells=v['cells'],truncated=v['incomplete'])
        q.setdefault('calibrated_delta',None);q.setdefault('calibrated_cpu',None)
        income.append(q)
    assert len(timers)==len(s['summary'])
    for x in s['summary']:
        g=timers[x['frame'],x['arm'],x['dose'],x['rule']]
        assert x['n']==g['n'] and x['change']==g['change'] and x['flips']==g['flips']
        for field,col in [('ms','cpu'),('miss','miss'),('hp','hp'),('win','net')]:same(g[field]/g['n'],x[col])
    assert len(samples)==proof['proof']['keys']
    return income,dict(stats,identities=len(set(worldkeys)),n=len(income),samples=len(samples),source=fh(p/'tables.gz')),samples
def summarize(rows,key):
    u=[x for x in rows if x['second']is not None]
    def corr(a,b):
        if len(u)<3 or not all(np.std([x[m]for x in u])>0 for m in (a,b)):return None
        return float(np.corrcoef([x[a]for x in u],[x[b]for x in u])[0,1])
    tally={}
    for name in ('width','outcome','cross','same_bound','real_now','real_next','d1','k1_delta','k2_delta','k4_delta','k8_delta','bill_delta','calibrated_delta'):
        z=[x[name]for x in rows if x[name]is not None];tally[name]=fmean(z)if z else None
    return dict(tag=key[0],frame=key[1],slice=key[2],n=len(rows),donors=len({x['master']for x in rows}),
             same_lead=sum(x['first_unchanged']for x in rows),saturated=sum(x['saturated']for x in rows),
             positives=sum(x['outcome']>0 for x in rows),negatives=sum(x['outcome']<0 for x in rows),
             scored=len(u),switch=sum(x['changed']for x in u),flips=sum(x['flip']for x in u),
             corr_c1=corr('first','outcome'),corr_c2=corr('second','outcome'),corr_split=corr('left','right'),**tally)
def main():
    t=read(D/'DEEP-INDEX.json')
    for n,h in t['tables'].items():assert fh(D/('DEEP-'+n+'.csv'))==h
    rows=[];checks=[];keys=set();groups=defaultdict(list)
    for note in t['runs']:
        tag=note['tag']
        additions,control,verification=trial(tag,note)
        assert not keys.intersection(verification)
        keys.update(verification)
        checks.append(dict(tag=tag,**control));rows.extend(additions)
        for x in additions:
            subs=['all','capped'if x['saturated']else'unsaturated']
            if x['role']=='trade':subs.append('more'if x['visible_hp']>0 else 'less')
            for cut in subs:groups[tag,x['role'],cut].append(x)
    # A common column order includes both calibrated and pilot rows.
    assert all(set(x)==set(rows[0])for x in rows)
    table=[summarize(v,k)for k,v in sorted(groups.items())]
    files={k:put(D/(k+'.csv'),csvtext(v))for k,v in [('DEEP-PAIR',rows),('DEEP-CROSS',table)]}
    print(put(D/'DEEP-CHECK.json',dict(files=files,proof=fh(D/'DEEP-INDEX.json'),stats=checks,
            reader=fh(Path(__file__)),total=len(keys))),checks)
    for x in table:
        if x['slice']=='all':print(*(x[k]for k in ('tag','frame','n','switch','outcome','cross','width','k8_delta','corr_c2')))
if __name__=='__main__':main()
