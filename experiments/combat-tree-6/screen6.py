from run6 import *
def first():
    xs=dict(B=config('B'),off=config('P',0),L=config('L',2600),P=config('P',2600),I=config('I',2600),T=config('T',2600),H=config('H',2600))
    xs.update(Plo=config('P',700),Phi=config('P',7200),Hlo=config('H',700),Hhi=config('H',7200))
    return xs
def collect(tag,items,folder,n=16,more=False):
    pins();rows=group('pilot')
    def task(k):
        with serve(tag)as p:
            for i in range(k,n,4):
                key=number('pilot6',rows[i]['entry'])
                file=f'{folder}/{i}.gz'
                if (OUT/file).exists():continue
                r=rows[i];games={}
                for label in rotate(items,i):
                    x=items[label];budget=int(label[1:])if label.startswith('b')else None
                    v=game(p,r,key,x,budget=budget,log=0 if more else 1)
                    valid(v,x[0]);games[label]=v
                b=games['B']
                for a,v in games.items():
                    if not a.startswith('b'):prefix(b,v)
                baseline=old.play(p,r,key)
                assert old.tape(baseline)==old.tape(b) and baseline['B']==b['B']
                if 'off'in games:assert old.tape(b)==old.tape(games['off'])
                x=prior.battle(p,r,key);prior.valid(x)
                save(file,dict(plan=items,tag=tag,key=key,i=i,entry=r['entry'],games=games,base=baseline,X=x))
                if i%4==0:print(folder,i,now())
    with ThreadPoolExecutor(4)as pool:list(pool.map(task,range(4)))
    report(folder,n)
def report(folder,n):
    rows=[get(f'{folder}/{i}.gz')for i in range(n)]
    for key in list(rows[0]['games'])+['X']:
        vs=[r['games'][key]if key!='X'else r['X']for r in rows]
        print(key,round(sum(v['wall']for v in vs)/1e6),sum(v['B'][0][0]for v in vs),sum(v['B'][0][3]for v in vs),
         sum(flat(r['games']['B'])!=flat(v)for r,v in zip(rows,vs)),
         sum(j[4]==1 for v in vs for j in v['T']),sum(z[-1]for v in vs for z in v.get('J',[]))//1000000)
if __name__=='__main__':collect('a',first(),'screen')
