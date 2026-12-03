"""Apply a fresh confirmation reservation only in the final-evaluation process."""
from night_inputs import CFG,LOG,OUT,read

def apply_reservation():
    if (LOG/"interruption-1767/supervisor.json").is_file():
        extra=read(OUT/"recovery.json")
        for key in ("confirmation_donors","confirmation_full"):CFG[key]=extra[key]
