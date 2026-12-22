"""Rectangular transport adapter. Baseline submit code is frozen."""
import propose
from alignment import allfit
from local import job,sys
if __name__=='__main__':
 cold='cold'in sys.argv
 propose.readfit=allfit
 with job('dispatch-cold' if cold else 'dispatch'):propose.write(cold)
