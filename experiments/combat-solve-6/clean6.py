"""Final release tests with empty Cargo output and the pinned local toolchain."""
from lock6 import *
import build6
if __name__=='__main__':
    locked();target=Z/'target-clean';assert not target.exists()
    for tool in ('rustc.exe','cargo.exe'):
        print(build6.execute(LIB,[str(TOOLS/tool),'-Vv'],tool.split('.')[0],target))
    out=build6.cargo(LIB,'test --lib','final-unit',target)
    assert '16 passed; 0 failed'in out
    print(out[-195:]);locked()
