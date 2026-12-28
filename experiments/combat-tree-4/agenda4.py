from runner4 import *
ARMS='FRVQJTK'
SEEDS=[51,173]
def agenda():
    pins()
    assert get('design.json')['tier']=='L+'
    c=get('cv01/cal.json')
    assert c['variances']['estimated']<c['variances']['raw'] and 0<c['alpha']<1
    print(save('before-training.json',dict(time=now(),arms=ARMS,seeds=SEEDS,epochs=4,lr=.00025,
        source={p.name:digest(p)for p in HOME.iterdir()if p.suffix in ('.py','.rs')},
        target='Compare Q/uniform and T/targeted on same roots. Match J versus K for corrected labels. Uniform picks one eligible sibling independent of magnitude, T/K average this loss equally with highest abs change sibling. Require installed support for both, gap difference <=.20 and differences of reach through depth 1/2/3 <=.25. Exclude truncated commitments or same state. Differences of total HP, 1.5 weight. No suffix copied to unplayed actions.',
        design='F and R share rollout suffix origin. R,Q,T use raw, V,J,K corrected. Same exact NNUE5 seed, optimizer, batch order, update count, 128 new roots plus 48 FIT math and 48 FIT native replay points per batch. No fitting second/third-act planning outcomes. Output checkpoint every epoch. Independent branch refit uses no verification samples.',
        cv=c,choice='Use the statewise fitted coefficient. Modest held signal with cheap precommitted law. F/R retained as uncorrected controls. DEV screening mean continuous search across both seeds and 2 tickets/24 worlds initially all 50. If aggregate wall ratio not 0.93-1.07, recalibrate all arms once to 50/ratio rounded (36-64), identical rule. Among R,V,Q,J,T,K pick lowest DEV paid, ties prefer fewer losses then alphabetical. Do not promote F. Always keep a uniform-targeted pair at equal work, both seeds. No migration inspection before lock.',
        generation2='Optional only on positive DEV evidence: selected paired mean advantage >=0.30 vs E58 and beats F by both seeds with no regression in independently repriced high-value DEV decisions. Otherwise prioritize failure diagnosis. No second-generation substitution.',
        interventions='E to S full grid on all first-ticket dissenting first segments. Additional paired E58 prices on challenge roots with independently sampled low alternative and symmetric blocks of fresh strong rollouts. Report both streams separately. TREE3-45 read after selection only.'))
    )
if __name__=='__main__':agenda()
