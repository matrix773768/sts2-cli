"""Pre-specified scientific contrasts. All components use paired terminal damage."""
from search15 import *
TIERS=[('L',192,16),('M',128,8),('S',80,4),('engineering',40,4)]
PAIRS={
 'F':{'P0-5':['D.R3','D.X5'],'first':['D.R3','D.H53'],'second':['D.H53','D.X5'],
      '3to4':['D.R3','D.R4'],'4to5':['D.R4','D.X5'],'1to5':['D.G','D.X5']},
 'T':{'P0-3':['D.G','D.X3'],'P0-V':['Ae.X3','D.X3'],
      **{k+'-D':[k+'.X3','D.X3'] for k in 'ABC'},
      **{k+'-depth':[k+'.G',k+'.X3'] for k in ('A','Ae','B','C')}}}
SPEC=dict(pairs=PAIRS,axes={g:masks(n) for g,n in [('T',3),('F',5)]},cost={str(i):x for i,x in COST.items()},
    order='ascending integer seed; equal weight world / 3 independently chosen / elite & boss / 2 folds x 4 keys',
    keys='N full HP each arm. net = initial maximum minus actual ending HP or zero ending HP on death',
    bootstrap=dict(reps=30000,T=150003,F=150005,rng='PCG64',quantiles=[.025,.975,.05/6,1-.05/6]),
    require='frozen confirmatory panel completed; >=40 joint worlds and >=10 nonzero per P0; adjusted lower>0, both fold means>0',
    missing='incomplete supplemental credit does not drop complete pairs; interrupted production descriptive only',
    diagnostics=dict(predicted_gap=[0,1,3],strata=['assigned act','tier','initial size <=16, 17..22, >=23',
       'all pairs of card kinds in final deck seen together in RP14 full training endpoint vs any novel pair'],
       ties='0.5 if either tied; all 2016 unordered pairs',survey='4 independent distinct draws. local = 63/64 * sample covariance (ddof=1); full population ddof=0',
       reference='choose argmin by fold in matrix, score on other; tie lowest index',
       sensitivity='all leave-one-out; exclude two largest; their share of signed total'),
    tie='lexicographic base4, skip last',matrix='T smallest matrix hash, by act separately; no fill across acts',
    freeze='before any real confirm labels. P2 off; full matrix to 4 then next common prefix; no change after',
    extras='no ensemble, no training, no promotion, no deployment')
def verdict(panel_complete,n,nz,lo,folds):
    if not panel_complete or n<40 or nz<10:return 'insufficient'
    return 'confirmed' if lo>0 and min(folds)>0 else 'unconfirmed'
