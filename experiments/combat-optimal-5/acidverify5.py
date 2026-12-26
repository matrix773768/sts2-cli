"""Recompute first-turn minima by the physical subset reader.
This result applies only inside a declared restricted action menu.
"""
from acidshort5 import *
def review(tag,secs):
    d=before(tag);plan=read(d/'plan.gz')
    m=Machine(plan['engine']);x=base();stop=time.monotonic()+secs
    for i,(key,v)in enumerate(sorted(plan['cases'].items(),reverse=True)):
        if left()<4400 or time.monotonic()>=stop:return
        dest=d/f"independent/{key}.gz"
        if dest.exists():continue
        while ram()[1]<6.8e9 and left()>4400:time.sleep(15)
        s=d/f"rows/{key}.gz";entry=read(s);assert entry['row']==v
        rec=entry['rec'];g=Game(branch(x,v['example'],v['mode']))
        assert key==signature(g)
        if i%100==0:print(i,len(plan['cases']),now(),flush=True)
        a,b,c=g.units(1);assert (b*c**a*1000000).bit_length()<1024
        u=stamp(m)
        q=m.call(g,'inspect',g.init,1,a,b,c,1570000,1570000,0,'-');z=stamp(m)
        r=dict(k=key,source=hashfile(s),wall=z[0]-u[0],cpu=z[1]-u[1],peak=z[2],at=now(),full=q)
        if q[0]!='stop':
            val=str(F(int(q[0],16),int(q[1],16)))
            assert int(q[1],16)==b*c**a
            assert 'value'not in rec or val==rec['value']
            r['value']=val
        store(dest,r)
    m.close()
def tabulate(tag,pub):
    d=before(tag);plan=read(d/'plan.gz')
    table=[];stats=Counter();out=defaultdict(Counter)
    for key,v in sorted(plan['cases'].items()):
        path=d/f'rows/{key}.gz';x=read(path);a=x['rec']
        p=d/f'independent/{key}.gz';u=read(p)if p.exists()else {}
        if u:assert u['source']==hashfile(path)and u['k']==key
        if 'value'in a and 'value'in u:assert a['value']==u['value']
        state='both'if 'value'in a and 'value'in u else 'first'if 'value'in a else 'other'if 'value'in u else 'unknown'
        stats[state]+=1
        amount=F(a['value'])if state in ('both','first')else None
        for m,n in v['counts'].items():
            r=out[m];r['n']+=n;r['proof']+=n*int(state=='both')
            if amount is not None:
                r['covered']+=n;r['zero']+=n*int(amount==0);r['sum']+=n*amount
            if state=='both':r['dual']+=n*amount
        rec=dict(k=key,mode=v['mode'],cards='/'.join(v['example']),bare=v['counts'].get('bare',0),one=v['counts'].get('one',0),
            expanded=v['counts'].get('all',0),check=state,first=a.get('value',''),review=u.get('value',''),solver_ms=a['wall']/1e6,
            checker_ms=u.get('wall',0)/1e6,states=a.get('nodes',''),edges=a.get('edges',''),contingent=a.get('states',''),
            full_states=u['full'][2]if 'value'in u else '',full_edges=u['full'][3]if 'value'in u else '')
        table.append(rec)
    print(stats,len(table),now())
    for m,r in out.items():
        print(m,r,str(r['sum']/r['n']),float(r['sum']/r['n']))
        assert r['n']==16038
    if pub:
        assert all(v['proof']==v['n']for v in out.values())
        sheet('TRIPLES',table)
if __name__=='__main__':
    if sys.argv[1]=='check':review('a',int(sys.argv[2]))
    if sys.argv[1]in ('show','publish'):tabulate('a',sys.argv[1]=='publish')
