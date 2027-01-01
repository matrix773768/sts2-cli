"""Retrospective accounting on paired paths. No training, no selection or bias correction."""
from lab8 import *
def counter(u):return Counter(x[0]for x in u)
def main():
    records=[];ledger=[]
    tags=rows(D/'ENTRY.csv')
    for n in range(96):
        src=get(W/f'witness/{n}.gz');o=src['o'];start=src['entry']
        assert tags[n]['n']==str(n)
        m=get(W/f'fixed/{n}.gz');ix=o['ix'];z=m['results']['full']
        en=[x for x in start['enemies']]
        projected=[v for world in z for v in world if v.get('gap')]
        alltime=any(tuple(u['gap']['kinds']) and len(u['gap']['kinds'])==2 for u in projected)
        records.append(dict(n=n,cell=o['cell'],ok=int(m['supported']),turn=o['turn'],mult=int(len(en)>1),
            pressure=sum((a or (0,0))[0]*(a or (0,0))[1]for k,hp,a,p in en),two_alive=int(alltime),clock=int('clock'in tags[n]['tags']),
            hp=start['hp'],enemyHP=sum(x[1]for x in en),supply=int('supply'in tags[n]['tags']),
            quote_change=int(tags[n]['timing']),shared_switch=int(m['best']['shared']!=m['best']['full']),
            commissioned=int(m['best']['full']!=o['base'])))
        if not src['trajectories']:continue
        for u in range(16):
            data=[r for r in src['trajectories']if r['u']==u];data.sort(key=lambda x:x['a']!=o['base'])
            (a,b)=data
            assert a['a']==o['base']and b['a']==m['best']['full']
            row=dict(n=n,id=o['id'],u=u,delta=b['hp']-a['hp']);costs=[];hits=[]
            for path in [a,b]:
                charge=Counter();dealt={};turns=[]
                for f in path['frames']:
                    k=f['turn']-start['turn'];charge[k]+=f['fee'];turns.append(k)
                    # Damage progress only on initial, non-sentinel, single-enemy fights.
                    if len(en)==1 and len(f['enemies'])==1 and f['enemies'][0][0]==en[0][0]and f['enemies'][0][1]<10**6:
                        dealt.setdefault(k,en[0][1]-f['enemies'][0][1])
                if path['hp']>0 and len(en)==1:dealt[max(turns)+1]=en[0][1]
                hits.append(dealt);costs.append(charge)
            row['through0']=costs[1][0]-costs[0][0]
            row['through1']=row['through0']+costs[1][1]-costs[0][1]
            row['through2']=row['through1']+costs[1][2]-costs[0][2]
            row['paid']=sum(costs[1].values())-sum(costs[0].values())
            row['turns']=max(costs[1])-max(costs[0])
            common=sorted(set(hits[1]).intersection(hits[0]))
            row['attackgap1']=hits[1][1]-hits[0][1]if 1 in common else ''
            row['caught']=next((k for k in common if k>1 and hits[1][k]>=hits[0][k]),'')if 1 in common and row['attackgap1']<0 else ''
            ledger.append(row)
    table('EXPOSURES',records);table('FOLLOW',ledger)
    for k in ['ok','two_alive','mult','quote_change','shared_switch','commissioned']:
        print(k,sum(x[k]for x in records),sum(x[k]*x['ok']for x in records))
    for tag in ['multi','clock','supply','start','direct','potions','guard','stock_only']:
        selected=[x for x in tags if tag in x['tags'].split()]
        print(tag,len(selected),sum(int(x['ok'])for x in selected),sum(int(x['switch'])for x in selected))
    print('defer',Counter((bool(x['caught']),x['delta']>0)for x in ledger if x['attackgap1']!='' and x['attackgap1']<0))
if __name__=='__main__':main()
