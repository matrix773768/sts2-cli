"""Fresh post-nomination probe for Wave menus, including new short commitments.
The probes are unrelated to the 96 reference pairs and natural outcomes."""
from hub7 import *
import labor7, tactical7, horizon7
from play7 import version
def pose(group='varying'):
    original=tactical7.Reuse.candidates
    def candidate(obj):return horizon7.plus(obj.q,original(obj),2)
    tactical7.Reuse.candidates=candidate
    labor7.run('varyingCost','replan1',group,42,
      '0-0-144-0,0-1-96-0,0-2-96-0,14-0-144-0,100-0-48-0,14-2-48-0,22-0-72-0,0-3-48-0')
if __name__=='__main__':pose(*sys.argv[1:])
