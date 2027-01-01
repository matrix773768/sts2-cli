"""Independent accounting from FULL native trajectories and clock diaries.
Does not import controller, search, validation or primary analysis modules."""
from pathlib import Path
from collections import Counter,defaultdict
import csv,gzip,hashlib,json,math,orjson,numpy as np,sys
R=Path(__file__).resolve().parents[2]
D=R/'docs/combat-frontier-7'
W=R.parent/D.name
H=R.parent/'sts2-assets/experiment-logs'/D.name/'run01'
CELLS=['1Elite','1Boss','2Elite','2Boss']
def get(path):
    b=path.read_bytes()
    if path.suffix=='.gz':b=gzip.decompress(b)
    return orjson.loads(b)
def csvfile(name):
    with (D/(name+'.csv')).open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(k,x):
    path=D/(k+'.json')
    if path.is_file():
        assert get(path)==x
        return
    with path.open('x',encoding='utf8',newline='\n')as f:
        json.dump(x,f,separators=(',',':'),sort_keys=True,ensure_ascii=False);f.write('\n')
def near(a,b):
    assert math.isclose(float(a),float(b),abs_tol=2e-10,rel_tol=1e-12),(a,b)
def vector(row):return np.asarray([int(row['hp']),int(row['win'])],dtype=float)
def verify_counts(data,plan,rep=False):
    pairs=plan['otherPairs']if rep else plan['pairs']
    expected=csvfile('REPEAT_SCORES'if rep else'SCORES')
    assert [(r['arm'],r['base'])for r in expected]==[tuple(v)for v in pairs]
    panel=sorted({r['donor']for r in data if r['cell']in CELLS})
    M=len(panel);assert M==52
    boot=plan['bootstrap']
    # Rebuild paired contrasts directly. Use the same fixed bootstrap draws to
    # check the published interval endpoints, with no policy-specific resampling.
    draws=np.random.default_rng(boot['seed']).multinomial(M,[1/M]*M,boot['draws'])
    weights=np.vstack([np.ones((1,M)),1-np.eye(M),draws])
    grid=defaultdict(list)
    for r in data:
        if r['cell']in CELLS:grid[r['arm'],r['cell'],r['donor']].append(vector(r))
    vals=[]
    for q in expected:
        a,b=q['arm'],q['base']
        ok=np.ones(len(weights),bool)
        result=np.zeros((len(weights),2))
        shares=np.zeros(M)
        actual=0
        for c in CELLS:
            keys=[j for j,k in enumerate(panel)if grid[a,c,k]]
            deltas=[]
            for j in keys:
                x=grid[a,c,panel[j]];y=grid[b,c,panel[j]]
                assert len(x)==len(y)==(1+len(plan['streams'])if rep else 1)
                deltas.append((np.array(x)-np.array(y)).mean(axis=0))
                actual+=len(x)
            subset=weights[:,keys]
            delta=np.asarray(deltas)
            norm=subset.sum(axis=1)
            ok &= norm>0
            result+=(subset@delta)/np.maximum(1,norm[:,None])/4.
            shares[keys]+=delta[:,0]/(4*len(keys))
        assert actual==int(q['n']) and int(q['donors'])==M
        assert ok[:M+1].all()
        rejected=int((~ok).sum())
        assert int(q['missing'])==rejected and int(q['draws'])==len(draws)
        best=int(shares.argmax());assert q['bestDonor']==panel[best]
        near(q['contribution'],shares[best])
        for j,(estimate,low,high,drop)in enumerate([('gain','low','high','noTop'),('won','wonLow','wonHigh','noTopWin')]):
            interval=np.percentile(result[M+1:,j][ok[M+1:]],[2.5,97.5])
            near(q[estimate],result[0,j]);near(q[drop],result[best+1,j])
            near(q[low],interval[0]);near(q[high],interval[1])
        vals.append([a,b,*result[0].tolist(),rejected])
    return vals
def clocks(values,arms,rep):
    table=csvfile('REPEAT_CLOCKS'if rep else'CLOCKS')
    for line in table:
        m=line['arm'];area=line.get('scope','hard')
        indices=['firstNs','secondNs']if line['order']=='both'else[line['order']]
        chosen=[k for k,d in values.items()if area=='all'or (d['P']['cell']in CELLS)==(area=='hard')]
        events=[(k,key)for k in chosen for key in indices]
        def one(name):return np.array([float(values[k][name][q])for k,q in events])*1.e-9
        z=one(m);p=one('P');t=one('T')
        assert len(z)==int(line['n'])
        vals=[z.sum(),z.mean(),np.median(z),sorted(z)[math.ceil(.95*len(z))-1],z.max(),z.sum()/t.sum(),z.sum()/p.sum(),(z/p).max()]
        for item,v in zip(['total','mean','median','p95','maximum','T','P','maxP'],vals,strict=True):near(line[item],v)
        assert events[int((z/p).argmax())]==(line['id'if rep else'slowVsP'],line['which'])
    return len(table)
def verify(plan,rep):
    src='safety'if rep else'locked'
    pack=get(H/(src+'.gz'));expected=157 if rep else 337
    donors={r['donor']for r,b in pack}
    assert len(pack)==expected and len(donors)==52
    groups=get(H/'domains.json')
    allowed=[r for r in groups['reserve7']if r['occ']==1 and (not rep or r['cell']in CELLS)]
    assert [r for r,b in pack]==allowed
    assert not donors.intersection(r['donor']for group in ('reg','dev')for r in groups[group])
    arms=plan['otherArms'if rep else 'arms']
    layers=plan['moreRuns'if rep else'rounds']
    verified=plan['reviewExtra'if rep else'review']
    values=defaultdict(dict)
    for a in arms:
        rows=csvfile(('REPEAT_'if rep else'FIGHT_')+a)
        assert len(rows)==expected
        for z in rows:
            k=z['id'];assert a not in values[k] and z['arm']==a and z['status']=='verified'
            values[k][a]=z
    assert len(values)==expected
    timers=[];order=[];keyset=set()
    for j,label in enumerate(layers):
        base=H/'matches'/label
        diary=get(base/'order.json')
        assert diary['arms']==arms and diary['binary']==plan['builds'][j]
        assert diary['group']==src and diary['reverse']==bool(j)
        proc=get(base/'E.json');q=proc['identity']
        assert not q['denied']and q['control']==dict(records=1,binary=1,entry=3)
        assert proc['modes']=={m:plan['versions'][m]for m in arms if m not in ['P','T']}
        for header in diary['headers']:assert header['threads'][0]==1
        actual=[]
        for n,row in enumerate(diary['order']):
            at,i,a,offset,ns,res=row;k=res[0]
            assert (at,pack[i][0]['id'],a)==(n,k,res[1])
            assert (label,i,a)not in keyset
            keyset.add((label,i,a));actual.append((i,a))
            z=values[k][a]
            assert int(z['hp'])==res[3]
            online=int(z[['firstNs','secondNs'][j]])
            assert ns>=online>0 and abs(online*1e-9-res[2])<=.000051
        assert len(actual)==expected*len(arms)and set(i for i,a in actual)==set(range(expected))
        if j:assert actual==order[::-1]
        else:order=actual
        timers.append(dict(name=label,count=len(actual),startup=diary['ready']*1e-9,
             loop=diary['online']*1e-9,elapsed=diary['total']*1e-9,host=diary['headers']))
    totals=Counter()
    for index,(r,b)in enumerate(pack):
        key=r['id'];per={};unique=set()
        for arm in arms:
            z=values[key][arm]
            assert (z['donor'],z['cell'],z['enc'])==(r['donor'],r['cell'],b['enc'])
            archive=z['proof']
            if archive not in per:
                item=get(W/verified/archive/(key+'.gz'))
                c=item['native'];bind=c['proof']['binding'];f=item['frames'];seq=c['tape']
                assert bind['status']=='verified'and len(f)==len(seq)+1
                assert [x['index']for x in f[1:]]==seq
                assert bind['actions']==[p['detail'][i]for p,i in zip(f[:-1],seq,strict=True)]
                assert c['settled']==bind['hp']==f[-1]['settled']
                assert c['won']==bind['win']==bool(c['settled']>0)
                assert c['settled']>=0 and tuple(seq)not in unique
                assert sum(c['fees'])==c['paid']
                unique.add(tuple(seq));per[archive]=c
                totals.update(proofs=1,uniqueSteps=len(seq))
            c=per[archive]
            for k,val in dict(hp=c['settled'],win=int(c['won']),actions=len(c['tape']),paid=c['paid'],drink=c['drink'],discard=c['discard']).items():
                assert int(z[k])==val,(key,arm,k)
            totals.update(fights=1,moves=int(z['actions']),deaths=1-int(z['win']),roots=int(z['roots']),unresolved=int(z['cap']))
        if index%80==0:print('independent',src,index,totals['proofs'],flush=True)
    diag=get(H/'jobs'/(verified+'_0_0.json'))
    for a,b in [('fights','fights'),('moves','moves'),('roots','roots'),('proofs','unique'),('unresolved','unresolved')]:
        assert totals[a]==diag['tally'].get(b,0)
    assert len(list((W/verified).glob('*/*.gz')))==totals['proofs']
    return values,dict(counts=dict(totals),clocks=timers,proofTime=diag['elapsed']*1e-9,
        clockRows=clocks(values,arms,rep))
def main():
    frozen=D/'FROZEN.json'
    assert digest(frozen)=='84b3983bc8191e2ed1c1abfa65cd217d6c6bfe2b538b764c13463122900690ad'
    p=get(frozen);plan=p['plan']
    for path,h in p['files'].items():assert digest(R.parent/path)==h,path
    primary,result=verify(plan,False)
    aux,second=verify(plan,True)
    data=[r for a in primary.values()for r in a.values()]
    result['points']=verify_counts(data,plan)
    cells=csvfile('CELL')
    for row in cells:
        m=row['arm'];c=row['cell']
        subset=[q[m]for q in primary.values()if q[m]['cell']==c or c=='all'or
                c in ('hard','regular')and (q[m]['cell']in CELLS)==(c=='hard')]
        assert int(row['n'])==len(subset)and int(row['technical'])==0
        for k,j in [('hp','hp'),('wins','win'),('drink','drink'),('discard','discard'),('paid','paid')]:
            assert int(row[k])==sum(int(r[j])for r in subset)
    split=[]
    for k,a in aux.items():
        for m in ['P','T']+plan['replicate']:
            split.append(primary[k][m])
            for t in plan['streams']:
                x=m if m in ('P','T')else m+str(t)
                split.append(dict(a[x],arm=m))
    second['points']=verify_counts(split,plan,True)
    save('RECOUNT',dict(main=result,sensitivity=second,frozen=digest(frozen)))
    print('reproduced',result['counts'],second['counts'],flush=True)
if __name__=='__main__':main()
