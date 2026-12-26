from harborqa5 import *
PHROG='PHROG_PARASITE_ELITE'
def worms(reps):
    seeds=iter(itertools.islice(masters('development'),1200,4980))
    for j in range(reps):
        for cards in [['Bludgeon']*3,['PommelStrike','Bludgeon'],['IronWave','Inflame'],['ShrugItOff','Uppercut'],['TwinStrike','Hemokinesis'],['Thunderclap','Bludgeon'],['Whirlwind','Inflame'],['Whirlwind','Whirlwind']]:
            yield cards[0],dict(seed=seed(next(seeds),0,0),init=True,control=dict(enc=PHROG,elite=True,add=[[c,j%2]for c in cards]))
if __name__=='__main__':exercise(sys.argv[1],sys.argv[2],itertools.chain(worms(int(sys.argv[3])),port_cases(8),ruby(4),regression20()))
