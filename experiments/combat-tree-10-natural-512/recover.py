"""Resource interruption handling. Never replace a completed result or change a world."""
from playrun import *
def pending():
    rows={}
    lock=locked()
    for path in sorted((OUT/'incidents').glob('paired-*.json')):
        record=read(path);b=record['base'];a=b['arm'];i=b['i']
        assert b['token']==lock and b['phase']=='paired'
        assert any(s in record['error']for s in ('Not enough memory to allocate buffer for parsing','MemoryError','memory allocation of 4194304 bytes failed'))
        ticket=get(f'issued/paired/{a}/{i:04}.json')
        assert all(ticket[k]==v for k,v in b.items())
        assert (a,i)not in rows
        rows[a,i]=dict(base=b,incident=digest(path),original=sha(raw(ticket)))
    return list(rows.values())
def reproduce(record,rep):
    base=record['base'];i=base['i'];a=base['arm']
    k=slot('paired',a,i)
    assert not (OUT/k).exists()
    case=get('registry.json')['worlds']['paired'][i]
    assert base['donor']==sha(case['master'].encode())[:16]
    with combat(a)as conn,outer()as ss:
        x=runone(ss,conn,case['seed'])
    return dict(**base,result=x,interruption=record['incident'],repetition=rep)
def main():
    verify();guard(True)
    rows=pending()
    assert rows
    plan=dict(items=rows,code=digest(HOME/'recover.py'),freeze=locked(),
          decision='No outcome at interruption. Execute the locked policy twice in isolation on the same world. Require exact physical equality. Always retain the first complete transcript.')
    if not (OUT/'technical/plan.json').exists():save('technical/plan.json',plan)
    assert get('technical/plan.json')==plan
    if len(sys.argv)>1:
        index,rep=map(int,sys.argv[1:])
        assert rep in (1,2)
        r=rows[index];b=r['base'];i=b['i'];a=b['arm']
        save(f'technical/{a}-{i:04}-{rep}.gz',orjson.dumps(reproduce(r,rep)))
        return
    for r in rows:
        b=r['base'];i=b['i'];a=b['arm'];key=slot('paired',a,i)
        p=f'technical/{a}-{i:04}'
        if (OUT/key).exists():
            assert get(key)['interruption']==r['incident']and digest(OUT/key)==digest(OUT/f'{p}-1.gz')
            continue
        both=[]
        for rep in (1,2):
            t=f'{p}-{rep}.gz'
            if not (OUT/t).exists():
                subprocess.run([sys.executable,'-B','-X','utf8','-u',__file__,str(rows.index(r)),str(rep)],check=True)
            both.append(get(t)['result'])
        first,second=both
        assert first['world']==second['world'] and first['valid']==second['valid']
        for s,t in zip(first['fights'],second['fights'],strict=True):
            assert s['keys']==t['keys'] and s['public']==t['public']
            assert all(s['result'][k]==t['result'][k]for k in ('tape','projection','settled','fees','drink'))
        save(key,orjson.dumps(get(f'{p}-1.gz')))
        assert digest(OUT/key)==digest(OUT/f'{p}-1.gz')
        info('same world and combat decisions',a,i,save(f'{p}.json',dict(sha=digest(OUT/key),repeat=digest(OUT/f'{p}-2.gz'),
            steps=first['world']['steps'],fights=len(first['fights']),at=now())))
if __name__=='__main__':main()
