"""Fresh verification, sharing only the b5/b6 independent accounting."""
import reaudit12 as reader
from env12 import *
reader.DIR=DIR=OUT/'hive'
if __name__=='__main__':
    z=get('hive/freeze.json')
    assert z['parent']==digest(OUT/'repair/freeze.json')
    assert z['binds']['plan']==PLAN and z['tag']=='b7'
    reader.adapt(reader.base.run,lane=reader.cold,get=lambda k:read(DIR/k),
       save=lambda k,r:save('hive/'+k,r))(int(sys.argv[1]))
