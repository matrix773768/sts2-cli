from base13 import *
def amendment():
    assert not (W/'learn').exists()
    x=stage('drawB')
    assert x['counts']['full_ok']==x['counts']['supported']
    rule=D/'hand-build/rules/crates/sts2-core/src/hooks.rs'
    assert x['sampler']==digest(E/'deal13.py')
    freeze('arrival',design=digest(W/'design.json'),before=digest(W/'drawA.json'),after=digest(W/'drawB.json'),
        cause='Public card cost is pile-dependent per hooks.rs 6255. Apply public FreeAttack/FreePower on hand entry in both arms. No actual D fields, sample exclusions or changes to support, shape, budget, random domains or evaluation.',
        native=digest(rule),updates=code('features13.py','net13.py','learn13.py','auditdraw13.py','deal13.py','design13.py'))
def lock():
    a=stage('pilot');check(a['code'])
    assert a['parameters']==116778
    guard(400000000)
    freeze('design',base=digest(W/'start.json'),pilot=digest(W/'pilot.json'),
        train=65536,tune=1024,report=2400,epochs=4,steps=8192,batch=128,threads=3,
        seeds=[1313,1314],banks=[13003,13004,13005,13006],arms=['H','M'],ks=[16,1,16,4],
        optim='AdamW lr .002 warmup 128 steps, cosine to .00025, decay .01, norm clip 4. MSE HP, half zero and half positive. No auxiliary labels.',
        select='Per arm/seed, minimum four-cell mean of (half zero + half K16 MSE) at each epoch on tune bank 13002. Tie earliest.',
        sampling='Each cell uniform subset of distinct owners by hash then uniform fight then C. For training traverse nonrepeating owner cycles until quota. Shuffle per epoch. Same order H/M. Report only after checkpoint freeze.',
        main='H16-H0 MSE macro by owner-cell then equal cells. Secondary H16-M16. Same owner multiplier across cells. 4000 replicates 13077. Costs include edge maintenance, cold reported separately.',
        tolerance='FP32 allclose rtol=2e-5 atol=0.0003 HP, tensor 0.00005. Locked identical calls bit equal. Mask or identity mismatches zero.',
        controls='H with marginalization, branch rearrangement preserving frequencies, query window swap or off. Probe only. H0 independent.',
        game='Use seed 1313 domain 13007. Fixed target 96 roots, 16 new conditions per unique commitment, historical 154 hard. Frozen Plan equally budgeted, all C leaves in simulated trials only. Lock root and fight lists before scoring.',
        code=code('base13.py','intake13.py','cache13.py','design13.py','deal13.py','features13.py','net13.py'))
