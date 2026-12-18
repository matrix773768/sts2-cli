from explore import *
def main():
    safe()
    v=read(Z/'pilot/worlds.json')
    assert len(v['refs'])==32
    rate=(v['splits']['32']-v['splits']['6'])/26
    extra=1.35*(v['splits']['6']+rate*1024)+1100
    assert extra<(STOP-now()).total_seconds() and free()>112000000000
    plan=dict(at=now().isoformat(),pilot=pin(Z/'pilot/worlds.json'),inventory=pin(Z/'inventory-train.json'),
        throughput=1/rate,projection=extra,n=1024,paired=128,k=4,holdout=8,confirm=16,
        seed=26121821,quota=dict(power=64,strength=20,draw=24,control=20),
        window='Same deployed menu to first C or terminal vs highest scoring opposite. If unavailable, one legal first action then W, including barriers. No future suffix for first action.',
        priority='power > strength > draw > control; stable digest per card, step and battle. Seek 3:1 forward/reverse, keep both directions. Fill any deficit from remaining power then other groups.',
        stage2='8 fresh paired keys for top eight positive and bottom eight negative forward power or growth roots, directional estimates only.',
        inference='by ancestor resampling of whole-root paired contrasts using PCG64, observed Y not positive part. No training.',
        source={k:sha(CE/k) for k in ('live.py','rp_worlds.py','rp_inventory.py','explore.py')})
    print(put(Z/'scale.json',plan),extra,flush=True)
if __name__=='__main__':main()
