"""Resolve this task's own ticket producer even when upstream prepends a namesake."""
import fixed11 as f
import importlib.util
from pathlib import Path
import sys
p=Path(__file__).resolve().with_name('generate.py')
spec=importlib.util.spec_from_file_location('generate11',p)
producer=importlib.util.module_from_spec(spec)
spec.loader.exec_module(producer)
if __name__=='__main__':
    print('explicit path',p,'instead of',f.generate.__file__,flush=True)
    f.generate=producer
    f.price(*sys.argv[-3:])
