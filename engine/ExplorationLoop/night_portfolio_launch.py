"""Use the accepted Windows Job guard for each native or learning stage."""
from datetime import datetime
import os
import sys

from night_portfolio_paths import HERE, OUT, RAW, cutoff
import guard

if __name__=="__main__":
    module,*args=sys.argv[1:]
    where={"night_portfolio_scout":"scout","night_portfolio_diagnosis":"diagnosis",
           "night_portfolio_production":"production","night_portfolio_entry_probe":"production","night_portfolio_details":"production","night_portfolio_device_probe":"evaluation","night_portfolio_fit":"evaluation",
           "night_portfolio_eval":"evaluation","night_portfolio_archive":"archive"}[module]
    os.environ["FAST1_DEADLINE"]=datetime.fromtimestamp(cutoff(where)).astimezone().isoformat()
    guard.HERE,guard.OUT,guard.RAW=HERE,OUT,RAW
    status=guard.supervise(module,args)
    if module=="night_portfolio_archive" and not status:
        from night_portfolio_archive import seal_reclaimed
        seal_reclaimed()
    raise SystemExit(status)
