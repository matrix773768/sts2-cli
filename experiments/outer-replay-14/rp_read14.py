"""Independent replay of the published statistics before closing the study."""
from base14 import *
import verify14 as v
from pathlib import Path
def main():
    safe(False)
    cfg=v.check_inputs()
    choices=v.monitor(cfg)
    checked=v.raw_receipts()
    for panel in ['held','transfer']:
        v.panel(cfg,choices,panel)
    emit('recalculation.json',dict(native_rows=checked,panels=['held','transfer'],runs=len(cfg['runs']),
           summaries=320,contrasts=36,starts=len(choices),script=sha(HOME/'verify14.py'),
           selection=sha(JOB/'selection.json'),input_scores=sha(JOB/'scores.json'),
           reference=sha(HOME/'reference/rp14_metrics.py'),protocol=sha(LOCK14),summary=sha(RES/'summary.json')))
if __name__=='__main__':main()
