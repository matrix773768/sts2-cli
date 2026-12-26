"""Extend the development 103 enemy adapter to absorb FightMe."""
import grantbuild5
from nested5 import *
def patch():
    grantbuild5.PATCHES.append(('matches!(i,107|101|4|7|100|0|105|106|111|114|124|117|129)','matches!(i,103|107|101|4|7|100|0|105|106|111|114|124|117|129)'))
if __name__=='__main__':
    patch()
    if sys.argv[1]=='build':grantbuild5.build('nx32',32)
    if sys.argv[1]=='pack':
        from grand5 import build
        import grand5,inspect
        ns=vars(grand5).copy()
        exec(inspect.getsource(build).replace('cp','nxp'),ns)
        ns['build']()
    if sys.argv[1]=='test':
        import nested5,inspect
        ns=vars(nested5).copy()
        src=inspect.getsource(test).replace("['deck'][11:]","['deck'][10:]").replace("upgrade=[1]","upgrade=[2,3],remove=[0]")
        # Development generator stops after 300k proposals. Keep the 11,723
        # originals byte-for-byte, append 777 fresh ranks in the earlier unused gap.
        src=src.replace("iter(itertools.islice(masters('development'),off,None))",
            "itertools.chain(itertools.islice(masters('development'),off,None),itertools.islice(masters('development'),196000,196777))")
        exec(src,ns)
        ns['test']('chainB','nx32',12500,207200)
