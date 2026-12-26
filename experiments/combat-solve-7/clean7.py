"""Final release tests with empty Cargo output and the pinned local toolchain."""
from lock7 import *
import build7
if __name__=='__main__':
    locked();target=Z/'target-clean';assert not target.exists()
    for tool in ('rustc.exe','cargo.exe'):
        print(build7.execute(LIB,[str(TOOLS/tool),'-Vv'],tool.split('.')[0],target))
    out=build7.cargo(LIB,'test --lib','final-unit',target)
    assert '21 passed; 0 failed'in out
    print(out[-195:]);locked()
