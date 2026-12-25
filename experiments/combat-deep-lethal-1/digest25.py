"""Cold cross-panel report. No simulator, solver, retained test labels or future-order keys."""
from checkback25 import *
def groups():
    return [('stage1','backmain'),('stage2','backmore'),('stage4','backfour'),('stage6','backsix')]
def sample(name,tag,r):
    proof=read(D/tag/'policy'/name);p=read(D/r['tag']/'actual'/name)
    u=read(D/r['source']/'trees'/name)
    b=proof['visible'];at=b['step'];players={}
    for k in ('P','W'):
        examples=[]
        for z in p['arms'][k]:
            w=z['receipt']['world']
            examples.append(dict(path=[explain(f['board'],a[2])for f,a in zip(w['night'][at:],w['settled'][0]['actions'][at:])],hp=w['settled'][0]['hp'],timed=z['hp']))
        players[k]=examples
    examples=[]
    for z in read(D/tag/'actual'/name)['actual']:
        w=z['raw']['world']
        examples.append(dict(path=[explain(f['board'],a[2])for f,a in zip(w['night'][at:],w['settled'][0]['actions'][at:])],
            hp=w['settled'][0]['hp'],line=z['line'],events=z['events']))
    return dict(public=b,arms=players,policy=proof['expect'],probability=[r['w'],r['n']],actual=examples,
       board_after_reveal=[[row[2]for j,row in enumerate(z['rows'])if j and z['rows'][j-1][1]=='EndTurn']for z in proof['trace']])
def main(dst):
    folder=Path(dst);entries=[];specimens={};missing=[];byk=Counter();why=Counter();ids={};all_names=set()
    for tag in ('scout','ladders','extended','four','six'):
        root=D/tag
        for v in read(root/'catalog.json'):
            name=v['path'];assert name not in all_names;all_names.add(name)
            bad=[i for i,n in enumerate(v['unresolved']) if n]
            byk[v['k'],not bad]+=1;why.update(bad)
            if bad:
                missing.append([tag,name,v['steps'],'+'.join(map(str,bad))])
            else:ids[name]=tag
    risk={}
    for source,tag in groups():
        z=D/tag;review=read(z/'review.json');assert review['rows']==fh(z/'results.gz')
        assert review['policies']==fh(z/'done.json') and review['baseline']==fh(D/source/'space.json')
        for r,v in zip(read(D/source/'baseline.gz'),read(z/'results.gz'),strict=True):
            name=v['name'];assert ids.pop(name)==r['source']
            assert v['ref']==[r['w'],r['hp']]and r['case']['path']==name
            if name in ('19-0-0.gz','25-0-0.gz','34-3-3.gz','61-1-2.gz','74-0-0.gz','131-0-0.gz','28-0-0.gz'):
                specimens[name]=sample(name,tag,r)
            if name=='61-1-2.gz':
                # A sensitivity analysis on two fixed native policy traces, not an extra native event.
                a=specimens[name];assert len({i['line'][0] for i in a['actual']})==1
                assert a['actual'][0]['line'][0]!=v['P']['initial'][0]
                for fee in (0,10,12):
                    p=statistics.mean(h-fee*int(not y)for h,y in zip(v['P']['end'],v['P']['timed']))
                    b=statistics.mean(h-fee*int(not y)for h,y in zip(v['actual'],v['hits']))
                    risk[str(fee)]=[p,b]
                assert risk=={'0':[76,71],'10':[66,66],'12':[64,65]}
                # Isolated negative control on native pair. Never use it to select a policy.
                assert len(a['actual'])==2
                hist=[sig(a['public'])]*2
                def feasible(q):return len(set(zip(hist,q)))==1
                assert feasible([i['line'][0]for i in a['actual']])and not feasible([0,1])
            # Exact-mass checks including losses.
            for k,values in [('P',v['P']['timed']),('W',v['W']['timed']),('Back',v['hits'])]:
                assert len(values)==v['worlds']
                assert sum(h>0 for h in values)+values.count(0)==v['worlds']
            v.update(panel=tag,origin=r['source'],hp0=r['entry'])
            entries.append(v)
    assert not ids
    def savecsv(f,rows):
        out=io.StringIO();w=csv.writer(out,lineterminator='\n');w.writerows(rows)
        record(folder/f,out.getvalue().encode())
    savecsv('UNRESOLVED.csv',[['panel','case','edges','reason_codes']]+missing)
    a=[['panel','case','level','worlds','oracle_wins','oracle_hp_sum','start_hp','P_pool','P_commit','P_wins','P_joint','P_final','W_pool','W_commit','W_wins','W_joint','W_final','Back_wins','Back_timed_hp_sum','Back_final','edges','rules']]
    for v in entries:
        z=[v['panel'],v['name'],v['level'],v['worlds'],*v['ref'],v['entry']]
        for k in ('P','W'):
            arm=v[k];z.extend([int(arm['pool']==v['ref']),int(arm['chosen'][:2]==v['ref']),arm['p'],int(arm['optimal']),statistics.mean(arm['end'])])
        z.extend([sum(h>0 for h in v['hits']),sum(v['hits']),statistics.mean(v['actual']),v['work'],v['rules']])
        a.append(z)
    savecsv('LADDER.csv',a)
    b=[['case','world','weight','P_timed','P_end','W_timed','W_end','Back_timed','Back_end','commitments','plan']]
    for v in entries:
        if v['level']=='S3':
            for i in range(v['worlds']):
                b.append([v['name'],i,'1/'+str(v['worlds']),v['P']['timed'][i],v['P']['end'][i],v['W']['timed'][i],v['W']['end'][i],v['hits'][i],v['actual'][i],v['events'][i],' > '.join(v['moves'][i])])
    savecsv('PROBABILITY.csv',b)
    record(folder/'EXAMPLES.json',specimens)
    summary=dict(count=len(all_names),resolved=len(entries),unresolved=len(missing),worlds=sum(v['worlds']for v in entries),
        edges=sum(v['work']for v in entries),reasons=dict(why),risk=risk,sets={str(k):[byk[k,True],byk[k,False]]for k in (0,2,3,4,6)},
        roots=len({v['name'].split('-')[0]for v in entries}),donors=len({v['m']for v in entries}))
    print(summary)
    summary['summary']=totals(entries)
    for k in ('S1','S2','S3'):
        rr=[v for v in entries if v['level']==k]
        print(k,[(v['name'],v['p']) for v in rr if v['level']=='S3'])
        for arm in ('P','W'):
            a=summary['summary'][k][arm]
            a['winmass_only']=sum(v[arm]['p']==v['ref'][0]for v in rr)
            a['late_failure']=sum(v[arm]['chosen'][:2]==v['ref']and not v[arm]['optimal']for v in rr)
            a['recovered']=sum(v[arm]['chosen'][:2]!=v['ref']and v[arm]['optimal']for v in rr)
            a['positive_total']=sum(max(0,statistics.mean(v['actual'])-statistics.mean(v[arm]['end']))for v in rr)
            a['negative_total']=sum(min(0,statistics.mean(v['actual'])-statistics.mean(v[arm]['end']))for v in rr)
        print({a:summary['summary'][k]['P'][a]for a in ('winmass_only','late_failure','recovered','positive_total','negative_total')})
    record(folder/'SUMMARY.json',summary)
    record(folder/'MECHANISMS.json',read(D/'diagnosis/audit.json'))
    record(folder/'PILOT.json', {key:read(D/key)for key in ['devplan2/verified.json','devfull/results.json','devfull2/results.json','devfull2/dual.json','devwhole2/verified.json','regress/checks.json']})
    record(folder/'BUILDS.json',{tag:{k:v for k,v in read(D/'build'/tag/'meta.json').items()if k in ('binary','compiler','modified')} for tag in ('d1','e2','e3','e4')})
if __name__=='__main__':main(*sys.argv[1:])
