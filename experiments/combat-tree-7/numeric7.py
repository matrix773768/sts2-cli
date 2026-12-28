"""Read-only independent reconstruction from original condition receipts, without importing score7."""
from site7 import *
from functools import lru_cache
def require(a,b):
    assert math.isclose(float(a),float(b),rel_tol=1e-11,abs_tol=1e-11),(a,b)
@lru_cache(None)
def resample(n):
    stream=random.Random(62025)
    return [bytes(int(stream.random()*n)for i in range(n))for _ in range(10000)]
def ci(x):
    if not any(x):return 0.,0.
    n=len(x);dist=sorted(sum(x[k]for k in col)/n for col in resample(n))
    return dist[249],dist[9749]
def which(a):
    if a.endswith('_E58'):return [(a[:-4],'E-B')]
    if a.startswith('E-G_vs_'):return [('E-G',a[7:])]
    special={'D_cost':('E-D','E-C'),'L-G_cost':('L-G','L-A'),'L-G_free':('L-G','L-U'),
             'L-G_guard':('L-G','L-R'),'E-A_cost':('E-A','E-U')}
    if a in special:return [special[a]]
    stem,mod=a.split('-')
    return [(u+'-'+('D'if mod=='inc'else mod),u+'-'+('P'if mod=='inc'else 'B'))for u in (('J51','J173')if stem=='S'else (stem,))]
def control(a):
    changed=next((q for q in a['T']if q[4]!=0),None)
    return 0 if changed==None else changed[4]
def audit():
    pins();z=get('lock.json')
    assert z['base']==BASE and z['engine']['sha']==digest(OUT/'build/g/serve.exe')
    assert digest(OUT/'lock.json')=='c780eee9723152bb1dbfecd364d4bedc67a4670ef1f8aed8e0d7cf5dfd6b520c'
    rows=past('pool.gz');assert len(set(s['master']for s in rows))==128
    master=[x['master']for x in rows];s5={x['master']for x in group('test')}
    changes={int(x['pos'])//4 for x in tab(SIX.parents[1]/'docs/combat-tree-6/SWITCH.csv')}
    groups=dict(all=list(range(128)),first=list(range(128)),later=list(range(128)),new5=[i for i,m in enumerate(master)if m not in s5],
             unseen6=[i for i in range(128)if i not in changes])
    assert len(groups['new5'])==35 and len(groups['unseen6'])==115
    files=list((OUT/'transfer').glob('*.gz'));n=len(files);assert n in (512,2048,4096)
    count=Counter();games=[];tags=Counter();tables=Counter()
    prices={(int(x['ix']),x['name']):x for x in tab('CONDITIONAL.csv')}
    ledger={(u[0],u[1]):u[2:]for u in get('summary/ledger.gz')}
    for ix in range(n):
        u=get(f'transfer/{ix}.gz');k,i=divmod(ix,128);row=rows[i]
        assert u['key']==number('tree7','locked',row['entry'],k)and u['i']==i and u['k']==k and u['world']==master[i]
        assert u['entry']==row['entry']and set(u['games'])==set(z['comparisons'][int(k>=4)+int(k>=16)])
        grouped={};count['conditions']+=1
        for a,v in u['games'].items():
            before=v['T'];src=control(v);b=v['B'][0]
            codes=b''.join(x[1].to_bytes(x[2],'little')for x in before)
            drank=sum(c in {82,84,85,86,87,92,94,95,96,97,118,119}for c in codes)
            assert b==[sum(x[3]for x in before),1,before[-1][16],drank]
            expected=ledger[ix,a];assert expected[:3]==[b[0],b[3],src]
            require(expected[3],v['wall']/1e6);require(expected[4],v['cpu']/1e6)
            assert ((ix,a)in prices)==(src in (1,5,6))
            if src in (1,5,6):
                d=prices[ix,a]
                if src==6:
                    q=v['J'][-1];low,hi=q[5],q[8]
                else:
                    q=v['J7'][-1];low,hi=q[11],q[16]
                assert F(expected[5])==F(d['guarantee'])==F(low-hi,Q)>0
                assert F(d['new'])<=F(hi,Q)<F(low,Q)
                if d['gain']:assert F(d['resolved'])-F(d['new'])==F(d['gain'])>=F(d['guarantee'])
                count['strict']+=1
            elif src==3:
                q=v['J7'][-1];assert q[15]==q[16]and q[17]<q[24]
                count['early']+=1
            else:assert src==0
            tags[a,src]+=1;count['games']+=1;count['segments']+=len(before);count['codes']+=len(codes)
            grouped[a]=(b[0],b[3],codes,v['wall'],v['cpu'],v['ns'],src)
        games.append(grouped)
    assert count['games']==len(ledger)
    for r in tab('TIMING.csv'):
        name=r['name'];vs=[u[name]for u in games if name in u];size=len(vs)
        assert int(r['won'])==int(r['n'])==size
        for key,index in [('paid',0),('ms',3),('cpu',4),('rust',5)]:require(r[key],sum(v[index]for v in vs)/size/(1e6 if index else 1))
        require(r['doses'],sum(x[1]for x in vs));times=sorted(v[3]for v in vs)
        for key,fract in [('p95',.95),('p99',.99),('maximum',1)]:require(r[key],times[math.ceil(size*fract)-1]/1e6)
        tables['timing']+=1
    for r in tab('WORK.csv'):
        k=r['name'];require(r['strict'],sum(tags[k,t]for t in [1,5,6]));require(r['early'],tags[k,3])
        require(r['frozen'],tags[k,5]);require(r['legacy_ok'],tags[k,6]);require(r['direct'],tags[k,1])
    for r in tab('PAIR.csv'):
        agg=[];up=dn=diff=nr=0;u0=u1=ms0=ms1=bottle=0
        pairs=which(r['name']);g=r['group'];keep=groups[g]
        for w in keep:
            y=[]
            for ix in range(w,n,128):
                if g=='first'and ix>=512 or g=='later'and ix<512:continue
                d=games[ix]
                if not set(sum(([a,b]for a,b in pairs),[]))<=set(d):continue
                for a,b in pairs:
                    x,z0=d[a],d[b];nr+=1
                    y.append(z0[0]-x[0]);u0+=z0[0];u1+=x[0];ms0+=z0[3];ms1+=x[3];bottle+=x[1]-z0[1]
                    diff+=x[2]!=z0[2];up+=y[-1]>0;dn+=y[-1]<0
            assert len(y)==int(r['per'])*len(pairs)
            agg.append(sum(y)/len(y))
        idx=max(range(len(agg)),key=lambda i:abs(agg[i]));lo,hi=ci(agg)
        for key,val in dict(pairs=nr,masters=len(keep),old=u0/nr,new=u1/nr,old_ms=ms0/nr/1e6,new_ms=ms1/nr/1e6,
            changed=diff,gain=up,harm=dn,dose_delta=bottle,mean=sum(agg)/len(agg),low=lo,high=hi,omit=keep[idx],
            drop=sum(agg[:idx]+agg[idx+1:])/(len(agg)-1),plus=sum(x>0 for x in agg),minus=sum(x<0 for x in agg)).items():
            require(r[key],val)
        tables['bootstrap']+=1
    for r in tab('VALUE.csv'):
        pairs=which(r['arm']);kind=r['kind'];den=int(r['den']);total=F()
        for (ix,name),d in prices.items():
            coeff=sum(int(name==a)-int(name==b)for a,b in pairs)
            if not coeff:continue
            if kind=='gain'and not d[kind]:
                assert r['arm'].endswith('-inc')
                mate=prices[ix,name[:-1]+('P' if name.endswith('-D')else 'D')]
                assert d['case']==mate['case'] and d['new']==mate['new'] and not mate['gain']
                continue
            total+=coeff*F(d[kind])
        assert total/den==F(r['exact']);require(r['mean'],total/den)
        tables['values']+=1
    for arm in z['native']:
        pair=[get(f'native/{i}.gz')['games']for i in range(32)]
        p=[q[arm]for q in pair]
        v,=[a for a in tab('NATIVE.csv')if a['arm']==arm]
        for key,amount in dict(mean=sum(g['loss']for g in p)/32,life=sum(g['settled']for g in p)/32,doses=sum(g['drink']for g in p),
              changed=sum(g[arm]['tape']!=g['B']['tape']for g in pair),max_ratio=max(g[arm]['clock']['wall']/g['P']['clock']['wall']for g in pair)).items():
            require(v[key],amount)
        count['native']+=len(p);count['moves_native']+=sum(len(q['moves'])for q in p)
    cold=get('check/math.json');v=get('check/witness.json')
    assert count['games']==cold['count']['games']and count['segments']==cold['count']['steps']and count['codes']==cold['count']['moves']
    assert count['strict']==v['strict']==len(prices)and count['early']+count['strict']==v['approved']
    assert count['moves_native']==get('check/full.json')['moves']
    print(count,tables)
    save('check/numeric.json',dict(count=count,tables=tables,lock=digest(OUT/'lock.json')))
if __name__=='__main__':audit()
