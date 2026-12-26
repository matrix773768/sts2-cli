from vitalqa5 import *
GARDENS='PHANTASMAL_GARDENERS_ELITE'
HARBOR=[IDS[14],IDS[20],GARDENS]
def port_cases(n):
    seeds=iter(itertools.islice(masters('development'),4560,10040))
    for j in range(n):
        for enc in HARBOR:
            for cards in [['Whirlwind','TwinStrike'],['ShrugItOff','PommelStrike'],['Uppercut','IronWave'],['Hemokinesis','Bludgeon'],['Inflame','ViciousCard']]:
                yield cards[0],dict(seed=seed(next(seeds),0,0),init=True,control=dict(enc=enc,add=[[nm,j%2]for nm in cards],elite=enc==GARDENS))
if __name__=='__main__':exercise(sys.argv[1],sys.argv[2],itertools.chain(port_cases(int(sys.argv[3])),ruby(8),regression20()))
