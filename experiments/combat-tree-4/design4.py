from collect4 import *
def design():
    p=stats()
    assert p['live']>95 and p['a'][1]==p['old'][1] and p['eligible']>=32 and p['a'][0]<1500
    old=get('roles.json')
    assert old['sizes']['fit'][0]>4096
    print(save('design.json',dict(time=now(),tier='L+',pilot=p,fit=8192,workers=6,
        plan='Chronological FIT schedule first all 4297 openings then 3895 with a different external key. Use only NNUE2 split=0 with frozen E58 and both NNUE5 chains. No natural search, no B2 data. Native history available for replay of NNUE5 FIT only.',
        variants='F,R,Q (uniform comparable pairs), targeted T over the same menus with larger prior-to-backup gaps, V,J if alpha certified. Matched order, optimizer, regularization, seeds. Check time on DEV only. Per-menu pair weight capped. Independent FIT repricing of ordinary, low rank and high correction. Monitor raw and posterior prices, created and eliminated disagreements.',
        cv='Only immediate law matching the full installed first layer. Uniform rank counter or slow enumeration. Alternate pilot worlds fit/check. Use common alpha if paired held within-state variance*cost improves. Otherwise alpha=0 globally.',
        protected='Exclude all TREE3 worlds. transfer 45 solely after selection, compare checkpoints using the paired public state. Keep E58 and the original B2 observations separate. No cherry-picking after migration.',
        target='Normal cumulative paid. 128 DEV migration x 4, Weak24, physical32. 0.30 mean with positive paired lower endpoint, time ratio 0.90-1.10. Guard against forgetting via common native replay and held II/III checks.',
        source=digest(OUT/'roles.json'),input={k:digest(OUT/f'groups/{k}.gz')for k in old['sizes']},binary=digest(exe('v1')))))
if __name__=='__main__':design()
