"""Rebuild outcomes from native proof boundaries and boss entries. No imports of the table writer."""
from corerun import *
import math
from fractions import Fraction
import numpy as np
def outcomes(y):
    data=y['result']
    if not data['valid']:
        end=data['world']
        assert data['status']in ('ActionLimit','ResearchGap','Truncated')
        a1=bool(end['act2_milestones']['boss1']);a2=False
    else:
        proof=data['proof']['boundary']
        assert data['proof']['actual']and data['proof']['outside']
        a1=proof['milestones']['boss1']is not None
        a2=not proof['death']
        assert a2==(proof['milestones']['boss2']is not None)
        assert a2==(data['status']=='Boss2Clear')
    entries=data['world']['ov_fights']
    ss=data['world']['settled']
    for k,s in enumerate(ss):
        e=entries[k]
        assert s['room']==e['room']and s['enc']==e['enc']
        if s['boss']:
            assert int(s['boss'])==e['entry']['act']and e['room']=='Boss'
            assert bool(s['win'])==(a1 if s['boss']==1 else a2)
    return dict(clear=int(a2),pass1=int(a1),reach2=int(any(e['entry']['act']==2 and e['room']=='Boss'for e in entries)),
        reach1=int(any(e['entry']['act']==1 and e['room']=='Boss'for e in entries)))
def test(pairs,diff,columns):
    lock=get('freeze.json')
    idx=np.random.default_rng(lock['seed']).integers(len(pairs),size=(lock['draws'],len(pairs)))
    assert len(diff)==12 and len(pairs)==512
    found=set()
    for row in diff:
        a,b=row['A_minus_B'];k=row['measure'];key=(a,b,k)
        assert key not in found;found.add(key)
        results=[(d[a][k],d[b][k])for d in columns]
        c=Counter(results)
        aonly=c[1,0];bonly=c[0,1];den=aonly+bonly
        assert int(row['A'])==c[1,1]+aonly and int(row['B'])==c[1,1]+bonly
        assert int(row['both'])==c[1,1]and int(row['neither'])==c[0,0]
        assert int(row['only_A'])==aonly and int(row['only_B'])==bonly
        assert float(row['delta'])==float(Fraction(aonly-bonly,len(results)))
        p=Fraction(sum(math.comb(den,r)for r in range(den+1)if abs(den-2*r)>=abs(aonly-bonly)),2**den)
        assert abs(float(p)-float(row['exact']))<1.e-13
        arr=np.asarray(results,dtype=np.int16)
        limits=np.quantile((arr[:,0][idx].sum(1)-arr[:,1][idx].sum(1))/len(results),[.025,.975])
        assert all(abs(limits[i]-float(row[key]))<1.e-12 for i,key in enumerate(('lo','hi')))
def verify_archive():
    records=get('historical.gz')
    byslot={r['slot']:r for r in table(ten.DOC/'FIGHTS.csv')if r['group']=='fresh'}
    assert len(set(r['slot']for r in records))==len(byslot)==2048
    bygroup=Counter()
    for r in records:
        z=byslot[r['slot']]
        assert int(z['P_hp'])==r['P_hp'] and int(z['P_won'])==r['P_win']
        assert (r['L_hp']>0)==bool(r['L_win'])
        bygroup['both'if r['P_win']and r['L_win']else'other']+=r['P_hp']-r['L_hp']
    assert bygroup['both']==1210 and bygroup['other']==-169
    for x in table(DOC/'P_ALL96.csv'):
        rows=[r for r in records if x['cell']in ('all',r['cell'])]
        assert len(rows)==int(x['n'])
        for k in ('win','hp','pot'):
            assert float(x[k])==sum(r['P_'+k]-r['L_'+k]for r in rows)/len(rows)
        assert int(x['rescue'])==sum(r['P_win']>r['L_win']for r in rows)
        assert int(x['loss'])==sum(r['P_win']<r['L_win']for r in rows)
    return bygroup
def interruptions(results):
    plan=get('technical/plan.json')
    assert plan['code']==digest(HOME/'recover.py') and plan['freeze']==digest(OUT/'freeze.json')
    bad=set()
    for r in plan['items']:
        b=r['base'];i=b['i'];a=b['arm'];k=f'technical/{a}-{i:04}'
        failed,=(OUT/'incidents').glob(f'paired-{a}-{i:04}-*.json')
        assert digest(failed)==r['incident']
        h=get(k+'.json')
        assert h['sha']==digest(OUT/f'paired/{a}/{i:04}.gz')==digest(OUT/(k+'-1.gz'))
        assert h['repeat']==digest(OUT/(k+'-2.gz'))
        u,v=[get(k+x+'.gz')['result']for x in ('-1','-2')]
        assert u['world']==v['world']and u['valid']and v['valid']
        assert [(x['public'],x['result']['tape'],x['result']['fees'])for x in u['fights']]==[(x['public'],x['result']['tape'],x['result']['fees'])for x in v['fights']]
        assert (a,i)not in bad
        bad.add((a,i))
    assert len(bad)==len(list((OUT/'incidents').glob('paired-*.json')))
    values={}
    for a,b in ('TP','PL','TL'):
        low=high=clean=up=down=n=0
        for i,row in enumerate(results):
            left=row[a]['clear'];right=row[b]['clear']
            low+=(0 if (a,i)in bad else left)-(1 if (b,i)in bad else right)
            high+=(1 if (a,i)in bad else left)-(0 if (b,i)in bad else right)
            if (a,i)in bad or (b,i)in bad:continue
            clean+=left-right;n+=1
            up+=int(left>right);down+=int(right>left)
        values[a+b]=dict(n=n,up=up,down=down,net=clean,low=low,high=high)
    return values
def run():
    verify()
    pairs=table(DOC/'PAIRS.csv')
    assert get('registry.json')==registry()
    lock=get('freeze.json')
    assert digest(OUT/'freeze.json')==get('separate/lock.json')['main']
    assert lock['code']=={k:digest(HOME/k)for k in lock['code']}
    results=[];tally=Counter();arm_hash={}
    for a in 'PTL':
        group='separate'if a=='L'else'paired'
        assert all(len(list((OUT/k).glob(mask)))==512 for k,mask in [(f'{group}/{a}','*.gz'),(f'issued/{group}/{a}','*.json')])
        arm_hash[a]=digest(OUT/('separate/lock.json'if a=='L'else'freeze.json'))
    for i,(z,p)in enumerate(zip(get('registry.json')['worlds']['paired'],pairs,strict=True)):
        keys=get(f'audit/paired/{i:04}.json')['arms'];data={}
        assert int(p['i'])==i and p['donor']==sha(z['master'].encode())[:16]
        for a in 'PTL':
            group='separate'if a=='L'else'paired'
            key=f'{group}/{a}/{i:04}';f=OUT/(key+'.gz')
            rec=read(f);issued=get('issued/'+key+'.json')
            assert all(rec[k]==issued[k]for k in ('i','arm','donor','token'))
            assert rec['token']==arm_hash[a]and rec['donor']==p['donor']
            assert keys[a]['sha']==digest(f)
            data[a]=outcomes(rec)
            assert all(int(p[a+'_'+k])==v for k,v in data[a].items())
            w=rec['result']['world']
            assert w['world']==z['seed']and len(w['tape'])==int(p[a+'_steps'])
            tally[a+'_steps']+=len(w['tape'])
            tally[a+'_drinks']+=sum(s['potions']for s in w['settled'])
            tally[a+'_fights']+=len(w['settled'])
        results.append(data)
    test(pairs,table(DOC/'DIFFERENCES.csv'),results)
    output=get('totals.json')
    for a in 'PTL':
        for k in ('steps','drinks','fights'):assert tally[a+'_'+k]==output['arms'][a][k]
    record=dict(at=now(),n=len(pairs),checks=12,totals=tally,old=verify_archive(),code=digest(HOME/'readback.py'),
                sensitivity=interruptions(results))
    info('readback',record,save('recount.json',record))
if __name__=='__main__':run()
