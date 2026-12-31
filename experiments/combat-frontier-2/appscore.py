from applications import *
from trial import execute,scores
names='C21,C20,C33,C00,B21'
def main():
    assert digest(W/'dev1.exe')==read(D/'LOCK-APP.json')['sha256'][W.name+'/dev1.exe']
    data=[]
    for i,a in itertools.chain([(0,1),(0,7),(0,10)],itertools.product(zones,decks)):
        raw=execute('dev1','flow',i,a,20,12,1,names,W/f'paid-{i}-{a}.csv')
        v=scores(raw,i,a)
        assert all(0==r['mass'] and r['R']>=-1e-8 for r in v)
        data+=v
        print(i,a,[round(r['R'],5) for r in v],flush=True)
    save(D/'APP-C.csv',data)
if __name__=='__main__':main()
