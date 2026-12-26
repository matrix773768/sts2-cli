"""Read-only repeatability check on the frozen inputs, including the withdrawn tape."""
from scope6 import *
from cold6 import audit
def replay():
    locked();gate()
    assert hashfile(H/'scope6.py')==read(D/'DOMAIN.json')['scope']
    rows=cases();data=actual(rows);n=0
    for r in rows:
        k=r['case'];z=read(Z/'final/b1'/(k+'.gz'))
        lab=Host()
        try:
            with worker('b1')as u:
                x=audit(r,data[r['entry']],lab,u,'b1',z)
                ref=read(Z/'cold/b1'/(k+'.gz'))
                assert ref.pop('source')==hashfile(Z/'final/b1'/(k+'.gz'))
                assert raw(x)==raw(ref),k
                n+=int(not veto(r))
        finally:lab.close()
        gate()
    print('identical',len(rows),'credited',n)
if __name__=='__main__':replay()
