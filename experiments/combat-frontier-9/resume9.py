"""Use the physical player-turn counter, not the fixed-panel round label."""
from f9 import *
import pairs_f9 as q,inspect
src=inspect.getsource(q.run)
assert src.count("o['turn']")==2
src=src.replace("assert boards[0]['turn']==o['turn']","assert boards[0]['round']==o['turn'] or boards[0]['turn']==o['turn']")
src=src.replace("-o['turn']","-boards[0]['turn']")
ns=dict(vars(q));exec(src,ns)
if __name__=='__main__':ns['run'](*sys.argv[1:])
