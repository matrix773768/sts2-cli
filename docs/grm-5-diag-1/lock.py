from core import *
def lock():
 assert not Path('plan.json').exists() and not list(D.glob('*.npz'))
 inputs()
 assert len(readtab('prior'))==24 and len(readtab('supervision'))==14
 assert js('inputs.json')['base']['head']=='2b2da61c0902f83154bf0908c451bab19f0922d4'
 assert Path('retest.log').exists()
 code={p.name:fh(p)for p in X.iterdir()if p.is_file()and (p.suffix in ['.py','.txt','.md'] or p.name in ['inputs.json','SHA256SUMS'])}
 plan=dict(at=now(),health=safety(),code=code,manifest=MAN,arms=ARMS,stages=STAGES,seeds=SEEDS,goals=GS,budgets=[64,128],
 design='Task unchanged. No training, no L6, no BV9 or run. No result in production stdout. Before revealing performance freeze remaining analysis and independent validation code with analysis-lock.json. Log any later repairs. Parent and handoff immutable.',
 production='probe.evaluate unchanged per arm/snapshot, checked writes in isolated run01. Verify old 32 and entire final panel. No stopping on metric. Four independent CPU single-thread jobs. Safety guard AC, 112 GB including 12 GB reserve, 2GB available memory; resume from checked arrays, never replace files.',
 primary='DV on new 2048, paired L3/u00256 minus L2 end. All four correct. Stratified ancestor bootstrap 5000 draws seed 500512. 8 equal cells. Leave each goal-reduction out in turn (goals 6,8,18). Bind all seven seeds to each group. Separate old 32/rest and all, dev2 first 384 paired individual. No significance declarations from auxiliary checks.',
 grid='512 new roots, same 30 conditions. Main measure both extrema correct, regular threshold. Report each, unequal, changes, triple, threshold effects. Normal and swapped paid prefix via probe, identical g7 reported once. Mandatory separate post-reduction submit diagnostic at first two stages only, correct paid prefix in normal order and one correct reduction. K64/128 total. Bootstrap whole worlds 5000 PCG 500513, paired L2 minus L3 and difference vs forced, no causal claim.',
 evidence='New panels all autonomous paths, compare exact field reads, matched intervention and all necessary reads, value and restricted symbolic column (commuting products; sum of two products), reduction and submission. Track any numerical-only match, next action, status. Separate first differing action vs first certifiable fault. Only attribute provable wrong reduction on correct expression and terminal dependency, separate confirmed wrong operand at final reduction. Extra actions and mere absence of milestone not proof. Report unlocated. All rows plus rows lost and rows of lost groups. First eligible examples by ascending group/row then seed. Include old rows 4,5 seed 51023.',
 verify='Separate cold process, full DV new at i=0,1; all other arm/stage/panel paths first 32 roots inclusive grid prefixes, dev 32. Independent scorer raw labels, cost, read masks, terminal and agreement of paired tables. Parent 32 all snapshots and full last by arm. Reconstruct training sampling from real pools, pinned mentor and getmemo, no update.',
 missing='No substitutions. Retry only the same identity with validated weights on technical error. Keep denominator, lower miss upper possible success, paired lower = current low minus base high and vice versa. Model invalid/timeout is an observed failure. No release on discrepancies.')
 h=put('plan.json',plan);put('plan.sha256',h+'  plan.json\n');print(now(),h)
if __name__=='__main__':
 with job('lock'):lock()
