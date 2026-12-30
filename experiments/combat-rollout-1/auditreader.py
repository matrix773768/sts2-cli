"""Post-lock CSV adapter. Fix the unrecognized codec alias in the audit only."""
import independent as reader
from envro import *
import csv
def table(name):
    with (DOC/(name+'.csv')).open(encoding='utf-8-sig',newline='')as f:
        return list(csv.DictReader(f))
if __name__=='__main__':
    reader.table=table
    reader.check()
    a=dict(at=now(),freeze=digest(OUT/'freeze.json'),roots=reader.recompute(),
           native=reader.combats(),tamper=reader.tamper(),adapter=digest(Path(__file__)))
    info(a,save('audit.json',a))
