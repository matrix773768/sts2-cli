"""Post hoc conditional integrations on observed prefixes. Do not conflate them with realized payoffs."""
from stats6 import effect
from match6 import *
def integrate():
    lock();d=tab('CONDITIONAL.csv');p=get('checks/live.json');agg=[]
    assert len(d)==len({(r['pos'],r['arm'])for r in d})==24
    assert all(sum(t[4]in (1,3)for t in g['T'])<=1 for pos in range(512)for g in get(f'math/{pos}.gz')['games'].values())
    for name,arms in [('E',['E-P']),('J51',['J51-P']),('J173',['J173-P']),('S',['J51-P','J173-P'])]:
        visits={(int(r['pos']),r['arm']):r for r in d if r['arm']in arms}
        for metric in ('at_choice','conditional','realized'):
            data=defaultdict(F);m=0
            for pos in range(512):
                q=get(f'math/{pos}.gz')
                for arm in arms:
                    a=q['games'][arm];b=q['games'][arm.split('-')[0]+'-B']
                    j=prior.control(a);w=q['world'];delta=F(0)
                    if j==None:
                        assert flat(a)==flat(b)and (pos,arm)not in visits
                    else:
                        m+=1
                        v=visits[pos,arm];assert v['source']=='proof'and j==int(v['step'])
                        assert v['base']and v['controller']
                        r,=[r for r in p if r['case']==f'{pos}-{arm}']
                        assert F(v['controller'])==F(r['policy']) and F(v['base'])>=F(r['L'])
                        assert F(v['base'])-F(v['controller'])==F(v['saved'])>=F(r['margin'])>0
                        assert int(v['observed'])==b['B'][0][0]-a['B'][0][0]
                        delta=F(dict(at_choice=r['margin'],conditional=v['saved'],realized=v['observed'])[metric])
                    data[w]+=delta/(4*len(arms))
            assert m==len(visits)and len(data)==128
            stats=effect(name,metric,{k:float(v)for k,v in data.items()})
            if metric=='realized':
                x,=[l for l in tab('PAIR.csv') if l['group']=='all'and l['arm']==('S'if name=='S'else name+'-P')and l['metric']=='hp']
                assert float(x['mean'])==stats['mean']and float(x['low'])==stats['low']and float(x['high'])==stats['high']
            agg.append(dict(**stats,exact=str(sum(data.values())/128),traces=512*len(arms),changed=m))
    table('VALUE.csv',agg)
    for r in agg:
        if r['metric']=='conditional':print(r['arm'],r['mean'],r['low'],r['high'],r['drop'])
if __name__=='__main__':integrate()
