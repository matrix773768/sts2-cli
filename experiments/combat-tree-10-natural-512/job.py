"""Re-use the job-object memory, power, disk and child-process supervisor."""
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'combat-tree-10/job10.py'
exec(compile(p.read_text('utf8').replace('from local10 import *','from corerun import *'),str(p),'exec'))
