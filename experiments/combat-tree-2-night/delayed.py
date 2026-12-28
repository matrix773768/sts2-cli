"""Forward opening failures inform a new development-only diagnostic. Frozen results remain independent."""
from postnorth import *
import highbank
from dataclasses import replace
def mod(c,k):return replace(c,por=c.por%1000+1000*k)
def roster():return ['46_8']+highbank.select()
def battles(tag='v40',src='bridge40',keys='',indices='0,1,5'):
    register()
    idx=[int(q)for q in indices.split(',')]
    keys=keys.split(',')if keys else roster()
    assert not set(keys)&set(get('north/lock.json')['quarantine'])
    fam=fresh()|fresh(NAT)
    assert not screen({k:fam[k]for k in keys})
    choices={k:{f'v{i}':mod(grid(fam[k]['prefix']['room'])['Tree'],i)for i in idx}for k in keys}
    keep(src+'/study.json',dict(build=pin(executable(tag)),script=pin(HOME/'delayed.py'),keys=keys,arms=idx,
            choices={k:{a:asdict(c)for a,c in t.items()}for k,t in choices.items()}))
    with service(tag)as h,observe(tag)as u,closing(Life())as pr:
        for j,k in enumerate(keys):
            order=list(choices[k]);y=j%len(order)
            for a in order[y:]+order[:y]:
                f=src+'/'+k+'-'+a+'.gz'
                if (OUT/f).exists():continue
                guard()
                v=live(h,pr,u,tag,fam[k],a,choices[k][a],entry=repaired)
                save(f,v)
                op=v['calls'][0]['d']if v.get('calls')else {}
                print(k,a,v.get('won'),v.get('paid'),round(v['whole']/1e6),op.get('word'),op.get('exact'),v.get('error','')[:80],flush=True)
                assert h.poll()is None and u.p.poll()is None and pr.p.poll()is None
def tab(src='bridge40',title='PAUSE'):
    from coldframe import audit,prior,receipt
    fam=fresh()|fresh(NAT)
    data=[]
    spec=get(src+'/study.json')
    with closing(Life())as p:
        for k in spec['keys']:
            r=fam[k]
            for a in spec['choices'][k]:
                v=get(src+'/'+k+'-'+a+'.gz')
                z=dict(key=k,room=r['prefix']['room'],enemy=r['prefix']['enc'],arm=a,ok=int(v['ok']),ms=v['whole']/1e6)
                if not v['ok']:
                    data.append(dict(z,error=v['error'][:150]))
                    continue
                w=p(**receipt(r,v),actions=[q['index']for q in v['steps']],history=True)
                prior(w[0])
                stats=audit(v,r['frame']|v['facts'],w)
                assert stats['achieved']==1
                records=[c['d']for c in v['calls']]
                q=records[0];keys=['raw','edges','d1','d2','d3','exact','issue']
                out={n:sum(t[n]for t in records)for n in keys}
                data.append(dict(z,commands=stats['commands'],calls=len(records),win=int(v['won']),paid=v['paid'],
                   drink=sum(t['detail'].startswith('DrinkPotion')for t in v['steps']),quote=q['quote']/1e9,
                   path=' '.join(map(str,q['word'].to_bytes(q['length'],'little'))),**{'open_'+n:q[n]for n in keys},**out))
    table(title+'.csv',data)
    for group in ['Elite','Boss']:
        for i in spec['arms']:
            a=[q for q in data if q['room']==group and q['arm']==f'v{i}' and q['ok']and q['key']!='46_8']
            if a:print(group,i,len(a),sum(r['win']for r in a),round(sum(r['paid'] for r in a if r['win'])),sum(r['commands'] for r in a),round(sum(r['ms']for r in a)),sum(r['raw']for r in a))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
