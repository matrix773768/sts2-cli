"""Bind the launch record without shadowing TREE-9 lab9."""
import sys
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
spec=spec_from_file_location('_frontier9_source',Path(__file__).with_name('lab9.py'))
src=module_from_spec(spec);spec.loader.exec_module(src)
globals().update({k:v for k,v in vars(src).items()if not k.startswith('_')})
sys.path.insert(0,str(E.parent/'combat-tree-9'))
