from screen6 import *
def arms():
    return dict(B=config('B'),b62=config('B'),b69=config('B'),b84=config('B'),
                low=config('R',1600,5,4,760,1,4),mid=config('R',6200,5,4,760,1,4),
                high=config('R',15800,5,4,760,2,4),narrow=config('R',6200,5,4,760,1,5),
                t=config('T',4200,5,4,760,1,4),h=config('H',6200,5,4,760,1,4,10000000))
def cases():
    pins()
    with serve('b')as p:
        for pos in (126,53,313,478,72,392,231):
            r,s,y=diagnostic(pos)
            inp=arms()['mid']
            v=game(p,r,0,inp,log=3,state=s);valid(v,6,False)
            b=game(p,r,prevkey(pos),config('B'))
            assert b['B']==prev(f'math/{pos}.gz')['games']['E-B']['B']
            a=game(p,r,prevkey(pos),inp,log=1);valid(a,6);h=prefix(b,a)
            plan=config('R',32000,1,4,760,2,0)
            probe=game(p,r,0,plan,log=1,state=s)
            print(pos,'mid',[(j[4],j[5]/Q,j[8]/Q,j[12])for j in v.get('J',[])],'replay',h,a['B'][0][0],b['B'][0][0],'ungated',probe['T'][0][4],probe['T'][0][12])
            save(f'controls/{pos}.gz',dict(mid=v,a=a,b=b,ungated=probe,params=inp))
        obs=[]
        for u in prev('checks/later392.gz'):
            s=prev('deeper/392.gz')['states'][u['node']]
            r=group('test')[392//4]
            v=game(p,r,0,arms()['mid'],log=3,state=s)
            obs.append(dict(k=u['node'],weight=u['weight'],s=s,v=v))
            print('392',u['weight'],v['T'][0][:7])
        save('controls/missed.gz',obs)
        for j in (76,609):
            u=prev(f'legacy/{j}.json');v=prior.band(p,dict(u,state=u['s']),u['s'])
            assert v['O']==prev(f'pilot/t{j}.gz')['O']
            save(f'controls/t{j}.gz',v)
def measure():collect('b',arms(),'trial',24,True)
if __name__=='__main__':
    for k in sys.argv[1:]:globals()[k]()
