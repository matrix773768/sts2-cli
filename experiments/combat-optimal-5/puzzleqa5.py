"""First-loss trigger. Test both enemy and self-hit activation in real and matched decks."""
from blade5 import *
from batch5 import wider
def sparse(n):
    seeds=iter(itertools.islice(masters('development'),1050,5450))
    for j in range(n):
        yield 'real.30962',prefix(30962)
        for enc in [IDS[1],IDS[4],IDS[7],IDS[0]]:
            for cards in [['Breakthrough','FightMe','Anger'],['IronWave','Uppercut','Breakthrough'],['FightMe','Hemokinesis','TwinStrike'],['Stomp','Breakthrough']]:
                yield cards[0],dict(seed=seed(next(seeds),0,0),init=True,control=dict(enc=enc,add=[[c,j%2]for c in cards],relics=['CentennialPuzzle','PaperPhrog','SparklingRouge']))
def favor(name,n,g,s,v,k,a,rng):
    if n%6==2 and k==0:return 0
    if n%3:
        for q in v:
            if 0<q<=64 and g.data[(q-1)//4][0]in [30,31]:return q
    return a
def special(ver,tag):
    assert not read(J/f'diff/{tag}.json')['bad']
    actual(ver,'dev',[30962],tag,wider)
    series(ver,tag,30962,real(30962),range(1,5),11500000,400000)
if __name__=='__main__':
    if sys.argv[1]=='test':exercise(sys.argv[2],sys.argv[3],itertools.chain(sparse(int(sys.argv[4])),blades(4),regA(1)),favor)
    if sys.argv[1]=='live':special(sys.argv[2],sys.argv[3])
