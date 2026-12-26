from opt import *
import inspect
if __name__=='__main__':
    t=time.perf_counter();boot('smoke')
    print('boot',time.perf_counter()-t,meter(),flush=True)
    a=host.live.arena
    print(inspect.getsource(a.cpu),host.engine.__class__,list(vars(host.engine))[:44],getattr(host.engine,'__file__',None))
    lab=Lab()
    for i,s in zip(ORDER,masters('development')):
        for b in (0,1,4):
            n=seed(s,i,b);f=lab.start(n);g=origin(i,b,f);results={}
            for k in 'PW':
                w,c=host.play(n,k)
                z=lab(seed=n,init=True,actions=w['tape']);assert w['audit_root_public']['board']==z[0]['board']==f['board']
                cnt=Counter();r,l,H=replay(n,z,cnt)
                results[k]=dict(time=c,loss=l,digest=sha(raw(z)),tape=w['tape'],events=cnt,cap=w['por']['cap'])
            store(f'smoke/{n}.json',results)
            print(i,s,b,rid(g),[(u['loss'],u['time'])for u in results.values()],meter(),flush=True)
    lab.close()
    print('done',now(),flush=True)
