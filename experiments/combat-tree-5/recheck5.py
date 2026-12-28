"""Cold revaluation, world-cluster arithmetic and original input checks, independent of report writer."""
from witness5 import *
from series5 import lock
import room5
def compare():
    z=lock();counts=Counter()
    evidence={}
    for label in ['E','S','Y']:
        q=room5.compute(DOC/f'keys{label}.csv',OUT/f'arithmetic/{label}.csv')
        c=next(r for r in tab('FLOW.csv')if r['arm']==label)
        assert q['worlds']==128 and q['rows']==int(c['games'])
        for a,b in [('trigger','hit'),('finite','finite'),('exact','exact'),('complete','taken')]:assert int(c[a])==q['raw'][b]
        for a,b in [('hp','saved_hp'),('left','room_lower_est'),('right','room_upper_est')]:
            x=next(r for r in tab('PAIR.csv')if r['arm']==label and r['metric']==a)
            assert all(abs(float(x[k])-v)<1e-6 for k,v in zip(('mean','low','high'),[q['means'][b],*q['marginal_95'][b]],strict=True))
        evidence[label]=q
    roster=group('test')
    arithmetic={a:room5.read(OUT/f'arithmetic/{a}.csv',room5.DATA)for a in evidence}
    for n,entry in enumerate(z['roster']['test']):
        i,j,key,w,e=entry
        m=get(f'math/{n}.gz');o=get(f'offline/{n}.gz')
        assert i*4+j==n and (w,e)==(roster[i]['master'],roster[i]['entry'])
        assert all([q['i'],q['j'],q['ticket'],q['world'],q['entry']]==entry for q in (m,o))
        for row in o['solves']:
            r=row['R'];unit,l,h,first0,nodes,sel,life=row['O'][0]
            assert unit==Q and life==0 and l==max(x[2]for x in r)and h==min(x[3]for x in r)and l<=h
            assert nodes==sum(x[9]for x in r)and all(x[9]<=v[2]for x,v in zip(r,z['stages']))
            if sel:assert r[sel-1][3]==h<INF
            else:assert h==INF
            counts['independent_offline_keys']+=1
        for lab,arm,seed,x,obs in [('E','E',58,'X','E'),('S','J51',51,'X','J51'),('S','J173',173,'X','J173'),('Y','E',58,'Y','early')]:
            b=m['games'][arm+'-B'];v=m['games'][arm+'-'+x]
            hit,y,lo,hi,base,hybrid,t1,t2,take=arithmetic[lab][w,e,str(key),str(seed)]
            assert [int(base),int(hybrid)]==[b['B'][0][0],v['B'][0][0]]
            assert abs(float(t1)*1e6-b['wall'])<.01 and abs(float(t2)*1e6-v['wall'])<.01
            ix=o['data'][obs]
            assert int(hit)==(ix!=None) and int(take)==any(q[4]==1 for q in v['T'])
            if ix:
                p,a=ix
                assert p==next(q[0]for q in b['T']if q[5]&(4 if lab=='Y'else 2))
                assert int(y)==int(base)-sum(q[3]for q in b['T'][:p])
                r=o['solves'][a]['O'][0]
                assert F(lo)*Q==r[1]and (F(hi)*Q==r[2]if hi else r[2]==INF)
            counts['pairs']+=1
    assert counts['pairs']==2048
    print(counts)
    save('checks/numeric.json',dict(count=counts,room=evidence,lock=digest(OUT/'lock.json')))
def deep():
    lock();totals=Counter();reports=[];after=[]
    with ref()as drv,old.serve('v1',MODELS)as controller,serve()as solver:
        rs=group('test')
        for f in sorted((OUT/'prices').glob('*.gz')):
            d=get(f);a=d['summary'];pos=a['pos'];ext=OUT/f'deeper/{pos}.gz'
            if a['limit']=='states'and ext.exists():
                z=get(ext)
                assert z['root']==d['root']
                d=z
            s=d['summary']
            reports.append(dict(s,arm=a['arm'],first_cap=a['limit'],rerun=int(a!=s)))
            keys=list(map(tuple,d['states']));root=d['idx']
            assert len(keys)==len(set(keys))and keys[root]==tuple(d['root']['s'])
            index={k:i for i,k in enumerate(keys)}
            t={q['k']:q for q in d['tree']}
            quotes={q[0]:q[2:]for q in d['opt']}
            assert len(t)==len(d['tree']) and t[root]['value']==s['base']
            rd=Reader(drv,rs[pos//4])
            @lru_cache(None)
            def price(n):
                if won(keys[n]):return F(0)
                u=t[n];total=F(u['c'])
                assert sum(y for _,y in u['links'])==u['d']>0
                for j,w in u['links']:
                    assert w>0
                    total+=F(w,u['d'])*price(j)
                assert total==F(u['value'])
                totals['policy_nodes']+=1
                return total
            vb=price(root);assert vb==F(s['base'])
            price.cache_clear()
            if pos in (53,72,126,392,478):
                for j,u in t.items():
                    q=old.roots(old.play(controller,rs[pos//4],0,flags=9,state=keys[j]))[0]
                    assert list(q['path'].to_bytes(q['l'],'little'))==u['path']
                    c,den,law=rd.segment(keys[j],u['path'])
                    assert c==u['c'] and den==u['d']and sorted(u['links'])==sorted([index[k],w]for k,w in law.items())
                    totals['fresh_decisions']+=1
            for opt in d['opts']:
                o=d['root']['a'][opt['i']]
                assert list(o[19].to_bytes(o[20],'little'))==opt['path']
                if not opt['hi']:continue
                l=h=F(opt['c'])
                for j,w in opt['links']:
                    if won(keys[j]):continue
                    z=quotes[j];assert z[2]<INF
                    l+=F(w*z[1],opt['d']*Q);h+=F(w*z[2],opt['d']*Q)
                assert F(opt['lo'])<=l<=h<=F(opt['hi'])
                totals['finite_options']+=1
            if s['minimum']and s['picked']and s['l']==s['h']:
                assert sum(F(s[k])for k in ('omitted','choice','later'))==vb-F(s['l'])
                totals['decomposed']+=1
            if pos==392:
                bill=t[root];diff=F(0)
                for j,w in bill['links']:
                    if won(keys[j]):continue
                    z=quotes[j];assert z[1]==z[2]
                    if F(t[j]['value'])==F(z[1],Q):continue
                    q=band(solver,rs[pos//4],keys[j],3,1)
                    pr=rd.inspect(keys[j],q)
                    assert pr['value']=='0' and t[j]['value']=='1'
                    opt=q['V'][0][2]
                    after.append(dict(node=j,weight=w,den=bill['d'],base=t[j]['path'],optimal_first=opt,proof=q))
                    diff+=F(w,bill['d'])
                assert diff==F(1,198)
        for a in tab('TIGHT.csv'):
            pos=int(a['pos']);d=get(f'checks/y/{pos}.gz')
            assert F(a['base'])-F(a['policy'])==F(a['saved'])
            assert F(a['lo'])<=F(a['policy'])<=F(a['hi'])
            assert d['ok']['value']==a['policy']
            totals['gap_degraded']+=F(a['saved'])<0
    table('DECOMPOSE.csv',reports)
    def semantic(rows):
        return [(x['node'],x['weight'],x['den'],x['base'],x['optimal_first'],x['proof']['O'],x['proof']['V'],
                 [r[:25]+r[26:]for r in x['proof']['R']])for x in rows]
    if (OUT/'checks/later392.gz').exists():assert semantic(get('checks/later392.gz'))==semantic(after)
    else:save('checks/later392.gz',after)
    save('checks/prices.json',totals)
    print(totals,[(x['weight'],x['base'],x['optimal_first'])for x in after])
if __name__=='__main__':
    for a in sys.argv[1:]:globals()[a]()
