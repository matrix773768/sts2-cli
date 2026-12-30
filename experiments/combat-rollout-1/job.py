"""Own job, receipts, disk guards and Windows commit limit."""
from pathlib import Path
src=Path(__file__).resolve().parents[1]/'combat-draw-1/job.py'
exec(compile(src.read_text('utf8').replace('from lab import *','from envro import *'),str(src),'exec'))
