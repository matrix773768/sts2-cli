"""Did the projection itself change a decision? No new fight or treatment selection."""
from lab8 import *
def run():
    import orjson
    switches=rows(D/'SWITCH.csv');ds=[]
    for name in sorted(set(x['id']for x in switches)):
        p=W/'forward/Joint'/(name+'.gz')
        d=orjson.loads(gzip.decompress(p.read_bytes()))['result']['world']
        for row in [x for x in switches if x['id']==name]:
            j=int(row['j']);l=next(l for l in d['search_log']if l['step']==j)
            opt=l['f6']['result7'];support=opt['join8']
            b=support['previous'];s=opt['pick']
            ids=[i for i,v in enumerate(opt['values'])if v is not None]
            flat={i:round(.85*(opt['values'][i]-opt['values'][b]),6)for i in ids}
            choice=max(ids,key=lambda i:flat[i])
            if flat[choice]<=.25:choice=b
            proj=lambda i:st.fmean(x[str(i)]['score']for x in support['columns'])
            ds.append(dict(id=name,j=j,common=int(row['prefix']),prior=b,flat=choice,actual=s,
               difference=proj(s)-proj(b),alone=int(choice==b),changed_vs_flat=int(choice!=s),whole=int(row['fullDelta'])))
    assert len(ds)==52
    table('NEUTRAL',ds)
    for grp in [ds,[s for s in ds if s['common']]]:
        print(len(grp),sum(x['alone']for x in grp),sum(x['changed_vs_flat']for x in grp),sum(x['difference']>0 for x in grp))
    print([r for r in ds if r['id']in ['w0192Boss','w1821Elite']])
if __name__=='__main__':run()
