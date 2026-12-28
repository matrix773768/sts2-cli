"""Load the original comparators in chronological order. Importing base10 eagerly
redirects the v7 projection to v8 before v7 even sees its own, shorter frame."""
from env5 import *
import acquire,admit5
sys.path.insert(1,str(HOME.parent/'combat-solve-8'))
import gates8 as g
assert g.compare7.__globals__['project7'] is g.project7 and 'wire8' not in sys.modules
acquire.base=lambda:g
admit5.enroll(sys.argv[1],*map(int,sys.argv[2:]))
