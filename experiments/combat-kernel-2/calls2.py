"""Replay-independent work decomposition. Count known output objects once at their creation sites."""
from reader2 import *
from tables2 import tableout
def run():
    import gc
    gc.disable()
    result=[];depth=[];tails=[]
    for tag in ('pilot','held'):
        folder=K/tag;s=load(folder/'start.json')
        total=collections.Counter();groups=collections.defaultdict(collections.Counter)
        for i in range(s['n']):
            g=load(folder/'data'/f'{i}.gz')
            tickets={a:v for _,a,_,v in g['trials']}
            for arm,v in tickets.items():
                z=v['proof']
                tails.append(dict(stage=tag,entry=i,arm=arm,searches=len(v['world']['search_log']),proof_B_s=z['b_proof_s'],proof_C_s=z['c_proof_s'],policy_ns=v['policy_ns'],total_cpu_ns=v['cpu'],outside_cpu_ns=v['cpu']-v['policy_ns'],wall_s=v['wall'],service_s=v['service_s']))
            for j,x in enumerate(tickets['H']['world']['search_log']):
                hv=x['nplan']['hv'];u=hv['counts'];d=x['stats']
                term=d['terminal'];C=d['stops'].get('C',0)-d['duplicates']
                assert x['count']==C+term
                total.update(steps=d['steps'],root=1,C=C,hits=d['duplicates'],ends=term,prefixes=len(x['prefixes']),candidates=x['count'],chance=d['chance'],attempts=d['attempts'],pops=u[2],siblings=u[15],initial=d['admitted'],pending=d['pending_visits'],known=d['known_draws'],invalid=d['invalid'])
                v=d['steps']/max(1,u[2]);group='a_under_1.5'if v<1.5 else 'b_1.5_to_2.5' if v<2.5 else 'c_at_least_2.5'
                h=groups[group];h.update(roots=1,steps=d['steps'],attempts=u[2])
                for k in ('RC','V','H'):
                    l=tickets[k]['world']['search_log'][j]
                    assert l['stats']==d and l['prefixes']==x['prefixes']
                    h[k]+=l['proposer'][0];h[k+'_wall']+=l['generation_ns']
        for group,z in sorted(groups.items()):
            depth.append(dict(stage=tag,segment_class=group,**z))
        result.append(dict(stage=tag,**total))
        print(tag,total,groups,flush=True)
    tableout('OBJECTS.csv',result);tableout('LENGTH.csv',depth)
    save(K/'proof-cost.csv.gz',flat(tails))
if __name__=='__main__':run()
