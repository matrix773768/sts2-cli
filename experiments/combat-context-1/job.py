"""Isolated process tree and exclusive writer. Use the existing DRAW guard."""
from pathlib import Path
src=Path(__file__).resolve().parents[1]/'combat-draw-1/job.py'
exec(compile(src.read_text('utf8').replace('from lab import *','from envcx import *'),str(src),'exec'))
