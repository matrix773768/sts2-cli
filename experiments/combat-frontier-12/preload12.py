"""Load the signed input panel before opening the file fence, as in arena12.
The first attempt to open it after connection was correctly denied before the first fight.
"""
import cross12
from lab12 import *
def swap():
    f=W/'panels/hard.gz'
    lock=read(W/'confirmed.json')
    assert digest(f)==lock['versions']['panels'][f.name]
    entrants=read(f)
    assert all(lock['hard'][r['id']]==[r['donor'],r['cell']] for r,b in entrants)
    def source(p):
        if p==f:return entrants
        return read(p)
    cross12.read=source
    cross12.run(*sys.argv[1:])
if __name__=='__main__':swap()
