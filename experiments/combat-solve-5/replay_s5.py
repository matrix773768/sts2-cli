"""Read-only after closure. Use one DEV admission per interpreter."""
from fixed_s5 import locked5
from cold_s5 import audit as audit_frozen
from batch_s5 import *
def replay(case_id):
    locked5()
    r,=[v for v in panel()if v['case']==case_id]
    x=actual([r])[r['entry']];lab=Host()
    try:
        with service('b1')as u:
            path=Z/f'final/b1/{case_id}.gz'
            z=audit_frozen(r,x,lab,u,'b1',read(path))
            assert raw(dict(z,source=hashfile(path)))==raw(read(Z/f'cold/b1/{case_id}.gz'))
            print(case_id,'FULL',len(z['events']),len(z['sides']),z['refs']['D'])
    finally:lab.close()
if __name__=='__main__':replay(sys.argv[1])
