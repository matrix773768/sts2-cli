from play5 import *
def measure():
    pins()
    with serve()as p:
        samples=[]
        for i,r in enumerate(group('dev')[:12]):
            k=get(f'pilot/base/{i}.gz')['k']
            arms=[58,70,78,90,0]
            trials={}
            for j in range(5):
                b=arms[(j+i)%5]
                if b:
                    v=old.play(p,r,k,0,b)
                    assert old.check(v)
                else:v=battle(p,r,k,'E',2,2,3,4);valid(v,2)
                trials[str(b)]=v
            samples.append(trials)
            print(i,[round(trials[str(b)]['wall']/1e6)for b in arms])
        print([(b,sum(row[str(b)]['wall']for row in samples)/1e9)for b in arms])
        save('pilot/pure.gz',samples)
if __name__=='__main__':measure()
