"""Read the first changed decision from cold-verified tapes. Never feed outcomes back to the solver."""
from analyse2 import *
from replay2 import records
import itertools
def index(d):
    war={(r['master'],r['cell']):r for r in d['war']}
    panel={r['entry']:r for r in d['panel']}
    cross={r['master']:r for r in d['cross']}
    for k in verified('phys/main')['files']:
        if k.endswith('.gz'):
            for x in records(Z2/k):
                r=war[x['s'],x['cell']];r['P']=x['row']['tape']
    for k in verified('reference')['files']:
        for x in read(Z2/k):
            panel[x['entry']]['P']=x['full']['world']['tape']
    for ix in range(480):
        for p in read(Z2/f'war/main/{ix:04}.gz')['items']:
            yield 'war',war[p['s'],p['cell']],p['runs']
    for k in verified('cross')['files']:
        for x in read(Z2/k):yield 'cross',cross[x['s']],x['runs']
    for k in verified('transfer')['files']:
        for x in read(Z2/k):yield 'panel',panel[x['meta']['entry']],x['runs']
def main():
    unlock();d=inputs2()
    forks=[];ranks=Counter();quotes=Counter();cases=[];peak=Counter()
    for scope,r,arms in index(d):
        if not r['ok']:continue
        ts={}
        for arm,v in arms.items():
            if 'error'in v:continue
            peak[scope]=max(peak[scope],v['peak'])
            ts[arm]=v['row']['tape']
            if arm=='g6':
                for part in v['row']['log']['parts']:ranks[str(part['t'])]+=1
            else:
                for h in v['row']['states']:
                    assert h['den']>=h['weight']>0
                    quotes[scope+'.'+arm+'.nontrivial']+=int(h['den']!=h['weight'])
                    for q in h['quote']:
                        if 'stop'in q['answer']:quotes[scope+'.'+arm+'.stop-'+str(q['t'])+'-'+q['answer']['stop']]+=1
        if 'P'in r:ts['P']=r['P']
        assert set(ts)==set(r['ok'])
        for arm,tape in ts.items():assert sha(raw(tape))==r['ok'][arm]['tape']
        for first,last in itertools.combinations(['P','w','c','plus','g6'],2):
            if first not in ts or last not in ts:continue
            a,b=r['ok'][first],r['ok'][last]
            if ts[first]==ts[last]:
                assert a['loss']==b['loss']and a['dead']==b['dead'];continue
            j=next(k for k,(x,y)in enumerate(zip(ts[first],ts[last]))if x!=y)
            v=dict(scope=scope,id=r['id'],enc=r['enc'],base=first,other=last,first_step=j,
               loss0=a['loss'],loss1=b['loss'],dead0=a['dead'],dead1=b['dead'],physical0=ts[first][j],physical1=ts[last][j])
            frames=[]
            for num,arm in enumerate((first,last)):
                row=arms[arm]['row']['states'][j]if arm in ('w','c','plus')else None
                if row:frames.append(row['public'])
                for k in ['label','weight','den']:v[k+str(num)]=row[k]if row else ''
                v['depth'+str(num)]=row['quote'][-1]['t']if row else ''
                v['value'+str(num)]=row['quote'][-1]['answer']['lo']if row else ''
            if len(frames)==2:
                assert frames[0]==frames[1]
                if v['depth0']==v['depth1']:cases.append(v)
            forks.append(v)
    print('same depth split',len(cases),cases[:1],flush=True)
    print('changes',Counter((v['scope'],v['base'],v['other'])for v in forks))
    sheet2(D2/'FORKS.csv',forks)
    save('qa/forks.json',dict(g6=ranks,totals=quotes,peak=peak,same_depth=cases))
    assert not cases
if __name__=='__main__':main()
