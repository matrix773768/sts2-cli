"""Retain capped graphs. Reprice exactly the same prefix with more room for policy states."""
from price5 import *
def extend():
    lock()
    todo=[(165,'Y',5),(241,'early',1),(69,'early',1),(392,'early',1)]
    def run(t):
        pos,name,j=t
        path=f'deeper/{pos}.gz'
        if (OUT/path).exists():return
        before=get(f'prices/{name}-{pos}-{j}.gz')
        assert before['summary']['limit']=='states'
        with serve()as p,old.serve('v1',MODELS)as frozen,old.serve('v35p')as tr,ref()as drv:
            v=case(p,frozen,tr,drv,pos,name,j,11000,False)
            assert before['root']==v['root']
            save(path,v)
            print(pos,v['summary'],v['seconds'])
    with ThreadPoolExecutor(3)as p:list(p.map(run,todo))
if __name__=='__main__':extend()
