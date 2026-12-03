"""Preserve the interrupted generation and isolate provisional evaluation without reading scores."""
from night_inputs import *

FILES=("supervisor.json","sealed.json","confirmed.json","confirm-lock.json","final-panel.json.gz","final","victories",
       "observed-victories","unrecovered-victories","supply/confirmation_donors","seal_final.log","confirm.log","ledger.log","archive_results.log",
       "ledger.json","training-curve.json.gz","development-curve.json.gz","external-files.json.gz","hp-distributions.json.gz")

def isolate():
    dest=(LOG/"interruption-1767").resolve()
    if dest.exists():raise FileExistsError(dest)
    assert read(LOG/"sealed.json")["update"]==1767 and (LOG/"confirmed.json").is_file()
    assert assets.sha(MODEL/"latest.pt")==read(LOG/"sealed.json")["latest"]["sha256"]
    dest.mkdir()
    pairs=[(LOG/k,dest/k) for k in FILES]+[(OUT/k,dest/"provisional-index"/k) for k in ("asset-index.json","checkpoints.json","compute.json")]
    pairs.append((MODEL/"sealed-latest",dest/"model-export"))
    for src,target in pairs:
        src=src.resolve();target=target.resolve()
        assert src!=LOG and src!=MODEL and src!=OUT and any(src.is_relative_to(p) for p in (LOG,MODEL,OUT))
        assert target.is_relative_to(dest) and target!=dest
        if src.exists():
            target.parent.mkdir(parents=True,exist_ok=True)
            src.rename(target)
    copyfile(MODEL/"latest.pt",dest/"committed.pt")
    copyfile(LOG/"train.log",dest/"train.log")
    save(dest/"incident.json",dict(update=1768,committed=assets.entry(dest/"committed.pt"),error="PermissionError WinError 5 publishing capacity.json",
          recovered=read(LOG/"io-recovery-test.json"),original_evaluation="quarantined before comparative analysis",new_reservation=read(OUT/"recovery.json"),
          inventory_database="retained live; attempted reservations are consumed",finished=time.time()))
if __name__=="__main__":isolate()
