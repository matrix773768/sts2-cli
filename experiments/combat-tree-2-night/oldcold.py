"""Recheck natural sequences against a fresh host, and rerun all compact decisions without histories or tickets."""
from transfer2 import *
from contextlib import closing
from fractions import Fraction
from coldframe import payment
def validate(x,arm,v,seq,t,h,u,grid):
    from scope8 import restored,compare8,edge8
    from cold8 import material,effect
    actions=[effect(f,k)for f,k in zip(seq[:-1],v['tape'],strict=True)]
    assert [payment(q['paid'])for q in seq[1:]]==v['bills']
    assert sum(v['bills'])==v['loss']and v['death']==(seq[-1]['settled']==0)
    assert sum(a.startswith('drink.')for a in actions)==v['drink']
    stats=dict(paid=v['loss'],commands=len(actions),decisions=0,random=0,inside=0,death=int(v['death']))
    if arm=='P':
        assert v['proof']
        return stats
    g=t.b.Game8(restored(x,seq[0]));s=g.init;pos=0
    assert v['off']==0 and v['paid']==v['bills']and v['full']['loss']==v['loss']
    for j,q in enumerate(v['quotes']):
        # The cold planner receives the public card catalogue and state;
        # the root ID, chosen path and native frame are absent.
        d,_=physical2.public_choice(h,grid,g,s,u,arm,j)
        assert d['path']==q['path'] and (arm=='r'or d['paid']==q['paid'])
        if arm=='r':assert t.raw(material(d))==t.raw(material(q))
        elif arm=='G':assert d['ix']==q['ix']
        else:
            assert all(d[k]==q[k] for k in ('state','m','j','quote','failed'))
            if arm in grid:
                assert q['report']['F']==d['report']['F'] and q['report']['M']==d['report']['M']
                assert not q['sampled']
        stats['decisions']+=1
        for z,a in enumerate(q['path']):
            if s is None and v['death']:break
            f,nf=seq[pos:pos+2]
            assert compare8(g,s,u,f)[a]==v['tape'][pos]and v['codes'][pos]==a
            after,fee,num,den=edge8(g,s,a,u,f['board']['hp'],nf)
            assert fee==v['bills'][pos]and 0<num<=den and Fraction(num,den)==Fraction(*v['law'][pos])
            stats['random']+=num<den
            if z+1<len(q['path']) and after is not None:
                assert num==den and nf['board']['turn']==f['board']['turn']
                # The immutable historical r operand includes deterministic
                # pending choices. Only TREE-2 requires a new root there.
                if nf['board']['choice']:
                    assert arm=='r'and 65<=q['path'][z+1]<=81
                    stats['legacy_choice']=stats.get('legacy_choice',0)+1
                stats['inside']+=1
            pos+=1;s=after
    assert s is None and pos==len(actions)
    return stats
def check(src='oldmatch',out='old-final',limit='0'):
    t=physical2.context();spec=get(src+'/lock.json')
    assert spec['source']==pin(HOME/'fieldtest2.py') and spec['users']==pin(OUT/'panel.gz')
    assert spec['receipt']==pin(OUT/'transfer.json')
    tag=spec['tag']
    assert spec['exe']==[pin(executable(k))for k in [tag,Z/'shareTree',OLD]]
    tasks=t.get(spec['ids'])
    assert t.info(tasks)==spec['sample'] and all(not physical2.blocked(r)for r in tasks)
    t.bind8()
    if int(limit):tasks=tasks[:int(limit)+1]
    data=t.b.actual(tasks)
    grid={k:Setup(**z)for k,z in spec['grid'].items()}
    totals=Counter()
    with closing(t.b.Host())as pr,t.worker8('end8')as u,physical2.engines(tag)as h:
        t.b.admits(tasks,data,u)
        for i,row in enumerate(tasks[1:],1):
            guard()
            k=row['rank'];f=f'{src}/{i}.gz';o=f'cold/{out}/{i}.json'
            if (OUT/o).is_file():
                prev=get(o);assert prev['input']==pin(OUT/f)and prev['check']==pin(HOME/'oldcold.py')
                totals.update(prev['counts']);continue
            print('recheck',i,k,flush=True)
            results=get(f);assert results['key']==t.key(row)
            counts=Counter();records=[]
            for wave in ['results','repeat']:
                if wave not in results:continue
                assert set(results[wave])==set(spec['arms'])
                for name,v in results[wave].items():
                    assert 'error'not in v
                    if wave=='repeat':
                        assert all(v[b]==results['results'][name][b] for b in ('tape','loss','bills','drink','death','hashes'))
                    seq=t.b.replay(pr,row,data[row['entry']],v)
                    rec=validate(row,name,v,seq,t,h,u,grid)
                    counts.update(rec);counts['runs']+=1
                    records.append(dict(wave=wave,arm=name,**rec))
            save(o,dict(input=pin(OUT/f),check=pin(HOME/'oldcold.py'),records=records,counts=counts))
            totals.update(counts)
    print(totals)
    save(f'cold/{out}/total.json',dict(inputs=len(tasks)-1,totals=totals))
if __name__=='__main__':check(*sys.argv[1:])
