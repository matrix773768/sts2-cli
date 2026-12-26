"""Read-only post-seal recosting without opening protected donors.
Feed only the public development root and the witness to the independent
physical-branch recurrence, in the reverse order of the supplemental table."""
from rescue5 import *
import tight5
def replay(full):
    rows=list(csv.DictReader((DOC/'REPRICE.csv').open()))
    assert len(rows)==21
    count=keys=0
    for r in reversed(rows):
        k=int(r['k']);n=int(r['states']);t=int(r['t'])
        if not full and not int(r['eq']):continue
        f=real(k);g=(tight5.Small if k==15490 else Game)(f)
        assert r['root']==sha(raw(f))
        d=J/r['directory'];name='choice.txt'if r['label']=='attain'else 'policy.txt'
        key='summary.json'if name=='choice.txt'else 'result.json'
        assert hashfile(d/name)==read(d/key)['policy']
        ver='bulk16'if full else 'm40b'
        m=Machine(ver,d)
        try:z=proof5.audit(m,g,g.init,t,0,n+1,name)
        finally:m.close()
        assert z['value']==r['value']and z['states']==n
        if int(r['eq']):assert r['value']==r['lower']
        keys+=n;count+=1
        print(k,n,z['value'],now(),flush=True)
    assert (count,keys)==((21,20951301)if full else (4,116985))
    print('public witness checks',count,keys)
if __name__=='__main__':replay('all'in sys.argv)
