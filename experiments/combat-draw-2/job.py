"""Use DRAW-1's single-writer, process-tree-bound resource controller."""
from pathlib import Path
src=Path(__file__).resolve().parents[1]/'combat-draw-1/job.py'
exec(compile(src.read_text('utf8').replace('from lab import *','from labd import *'),str(src),'exec'))
