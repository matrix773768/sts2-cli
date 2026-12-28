"""Reread South requests only after the four arms and P are finished."""
import transfer2
from south2 import *
from lastcold import prove
from coldframe import audit,receipt
from northproof import request
from passage2 import aggregate

def proof():
    w=setup_late()
    spec=get('south/lock.json')
    assert spec['spec']==pin(OUT/'south/plan.json') and plan()==get('south/plan.json')
    fam=fresh(AREA)
    data=[];stats=[];skip=Counter()
    with ExitStack()as stack:
        units=stage(stack)
        pr=stack.enter_context(closing(Life()))
        obs=stack.enter_context(closing(gates8.Probe('g3')))
        for k in spec['keys']:
            if k in spec['quarantine']:continue
            r=fam[k];tag=abi(r['frame'])
            h,u=units[tag]
            for arm in ['P',*spec['arms']]:
                for part in ['south','south/repeat']:
                    path=OUT/part/(k+'-'+arm+'.gz')
                    if part!='south'and not path.is_file():continue
                    v=get(path)
                    if not v['ok']:skip[arm]+=1;continue
                    guard()
                    dst=OUT/'southproof'/part/(k+'-'+arm+'.gz')
                    if not dst.exists():
                        row=dict(key=k,arm=arm,room=r['prefix']['room'],source=part,full_law=0,expanded=0,physical=0)
                        roots=[];q={};totals={}
                        if arm=='P':
                            row.update(audit(v,r['frame'],obs(**receipt(r,v),actions=v['tape']),True))
                        else:
                            row.update(prove(w,u,r,v,pr,obs))
                            roots,q,totals=request(h,v,r,k,arm)
                            assert totals['decisions']==row['decisions']
                        save(dst,dict(source=pin(path),stats=row,totals=totals,rows=roots,first=q))
                    cold=get(dst);assert cold['source']==pin(path)
                    if part=='south':data+=cold['rows']
                    stats.append(cold['stats'])
            print(k,len(stats),flush=True)
    print(len(stats),skip,{x:sum(int(q[x])for q in stats)for x in 'commands wins paid drink decisions edges full_law expanded physical'.split()})
    table('SOUTH-COLD.csv',stats)
    aggregate(data,'SOUTH-DEPTH')
if __name__=='__main__':proof()
