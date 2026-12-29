"""On fresh processes, re-evaluate public held states with slow native differential checks.
Also repeat selected audit price columns with identical tickets and no shared in-memory memo."""
from freeze_d2 import *
from points_d2 import *
from audit_d2 import prove
from collections import Counter
def roundtrip():
    pin=lock();result=Counter();hcount=Counter();out=[]
    for r,q,wire in roots('confirm'):
        x=r['arm']
        if hcount[x]>=(4 if x=='H'else 2):continue
        hcount[x]+=1;key=r['key']
        rv={'key':key,'arm':x}
        for c in ['test','prices']:
            flags,_,cost=DIAG[c]
            target=record(r,c)['trace']
            z=OUT/'runtime'/f'{time.time_ns()}.jsonl'
            seed=z.with_suffix('.check')
            n=0 if c=='test'else 12
            if n:seed.write_text(str(target['book'][1]),'ascii')
            trace=int(c=='test'and x=='H')
            with setting(D2=flags,D2_FUEL=100,D2_K=4,D2_PRICE=n,D2_TRACE=trace,D2_OUT=str(z),D2_SEED_FILE=str(seed)),closing(Client(TAG))as h:
                a=once_at(h,r,q,wire,fuel=580*cost,inspect=bool(trace),trace=bool(trace),audit_salt=30497+hcount[x])
            got=orjson.loads(z.read_bytes())
            assert all(got[k]==target[k]for k in ('idx','pre','post','menu','counter','work'))
            result['rebuilt']+=1
            if n:
                assert got['book'][:2]==target['book'][:2] and got['book'][2]==target['book'][2][:n]
                result['repeated_values']+=n*len(got['menu'])
            if trace:
                w=a['s'];result['blind']+=1
                assert w['work']['checks']>0
                result['native']+=w['work']['checks'];result['features']+=got['share'][0][16]
                result['prefix']+=got['share'][0][14]
                result.update(prove(got,flags,True))
            rv[c]=save('replay/'+key+'-'+c+'.gz',orjson.dumps(dict(details=got,answer=a)))
        out.append(rv);info(key,result['rebuilt'])
    assert len(out)==6
    info(result,save('recheck.json',dict(lock=pin,records=out,stats=result)))
if __name__=='__main__':roundtrip()
