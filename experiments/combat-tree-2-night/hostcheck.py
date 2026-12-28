"""Harness for post-transfer Rust units, separate from engine verification."""
from make2 import *
def unit(tag='v42b'):
    d=OUT/tag
    b.compile_one(d,'hostcheck',['--cfg','full','--test','--extern','combat_math_engine=libcombat_math_engine.rlib','experiment.rs','-o','hostcheck.exe'])
    q=subprocess.run([d/'hostcheck.exe','--test-threads=2'],cwd=d,stdout=-1,stderr=-2)
    save(d/'hostcheck.txt',q.stdout);print(q.stdout.decode(errors='replace')[-450:])
    q.check_returncode()
    assert b'bags_dont_count_physical_subsets ... ok'in q.stdout
def burden():
    from window2 import dev
    dev('v42b','burden42',indices='32,64')
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
