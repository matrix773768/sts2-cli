"""A pre-transfer stress test using procedural mixtures of supported effects."""
from support5 import *
# Bounded interactions, tested on both normal and weak starting boards.
EFFECTS='Anger Bloodletting Headbutt Rampage BattleTrance Stomp MoltenFist Breakthrough Hemokinesis AshenStrike Spite Unrelenting BodySlam BurningPact TrueGrit'.split()
BASIC='DefendIronclad StrikeIronclad Bash Bludgeon IronWave TwinStrike Dismantle PerfectedStrike Thunderclap Uppercut SetupStrikeCard RageCard Taunt Bully Peck Tremble Inflame Impervious ShrugItOff PommelStrike'.split()
RELS='StrikeDummy Orichalcum OrnamentalFan LetterOpener HappyFlower Vambrace Permafrost HornCleat SparklingRouge MiniatureCannon RippleBasin PaperPhrog Girya Vajra BronzeScales Anchor OddlySmoothStone'.split()
POTION='BlockPotion ExplosiveAmpoule FirePotion DexterityPotion StrengthPotion SpeedPotion SwiftPotion LiquidBronze'.split()
ENCS=[IDS[z]for z in (0,4,7,18,19,6,11,13,14,20)]+['FUZZY_WURM_CRAWLER_WEAK','NIBBITS_WEAK','SEAPUNK_WEAK','SLUDGE_SPINNER_WEAK','SHRINKER_BEETLE_WEAK']
def mixtures(n,off,revision):
    seq=iter(itertools.islice(masters('development'),off,off+n))
    r=random.Random(17543)
    for j in range(n):
        first=EFFECTS[j%len(EFFECTS)]
        enc=r.choice(ENCS)
        support=[k for k in EFFECTS if k!=first and not ({k,first}=={'Anger','Bloodletting'})]
        side=r.choice(support)if j%3==0 else None
        tags=[first]+([side]if side else [])+r.sample(BASIC,j%5)
        relics=r.sample(RELS,r.randint(0,2))
        pots=[]if j%4==0 else [r.choice(POTION)]
        ctrl=dict(enc=enc,add=[[k,r.randrange(2)]for k in tags],relics=relics,potions=pots,upgrade=r.sample([0,1,2,5,6,9],j%4))
        if revision>=1:revise(ctrl,revision)
        yield first,dict(seed=seed(next(seq),0,0),init=True,control=ctrl)
def revise(ctrl,revision):
    return
if __name__=='__main__':exercise(sys.argv[1],sys.argv[2],mixtures(*map(int,sys.argv[3:])))
