"""Chance-aware per-leaf certificates and independent policy re-entry, engineering panel."""
from inline7 import *
from attest7 import inspect
def scope(opts):
    n=128 if opts&32768 else 36
    return param(pre=n,depth=0,atoms=48,style=31,near=61 if opts&8192 else 33,tries=64,pre_ok=1,target=1)
def play(p,r,key,opts,b,m=0,s=None,flags=0,exec_now=True):
    cfg=old.cfg(m,b);cfg[-1]=opts<<16
    z=scope(opts)if opts and exec_now else param()
    y=ask(p,r,'game7',[*cfg,*z,key,flags,int(s!=None),*([*s,2]if s!=None else [])]);check(y,s==None)
    assert len(y.get('C7',[]))==(take(y) if take(y)!=None else len(y['T']))*(opts>=1024)
    return y
def plans7():
    basic=1024+8192;post=basic+2048
    return dict(B=(0,True),root=(8192,True),low=(1024+2048,True),pre=(basic,True),
        after=(post,True),debit=(post+4096,True),wide=(post+16384,True),long=(post+32768,True),
        both=(post+16384+32768,True),signal=(post,False))
def validate(tag):
    pins();ct=Counter();out=[];ev=[];seen=set()
    with serve(tag)as p,ref()as alt,old.serve('v1',MODELS)as base:
        for lab,r,s,b,_ in diag():
            if lab not in ('392','392-1520+2','392-1418','392-1520','53','313','72','478','dev4-2-58-1'):continue
            rd=Reader(alt,r)
            for name in ('B','after','pre','both'):
                opts,on=plans7()[name]
                v=play(p,r,0,opts+(512 if opts else 0),b,s=s,flags=2,exec_now=on)
                if not opts:
                    q=old.play(base,r,0,0,b,flags=9,state=s)
                    assert v['H']==q['H']and v['A']==q['A']
                if take(v)!=None:
                    j=v['J7'][-1];assert j[15]==j[16]==j[17]==j[18]==0
                    x=inspect(base,rd,s,v,scope(opts),b,0,False)
                    ct.update(x['counts']);ct['live']+=1
                    if lab=='392-1520+2':
                        assert x['counts']['forks']>=1;ct['hard']+=1
                newly=0
                for i,src,n,a,nodes,rows,*y in v.get('U7',[]):
                    assert len(y)==387 and n==scope(opts)[0]
                    ct['attempt']+=1
                    if (r['entry'],n,tuple(y))in seen:continue
                    seen.add((r['entry'],n,tuple(y)))
                    if newly>=10:continue
                    # Re-open on the observed state only. Never insert a fake terminal.
                    u=game(p,r,27,scope(opts),b,log=2,s=y)
                    assert take(u)==0 and u['K7'][0][3]==a and u['M7'][0][2]==nodes and u['M7'][0][4]==rows
                    check=inspect(base,rd,y,u,scope(opts),b,0,False)
                    ct.update(check['counts']);ct['reproduced']+=1;newly+=1
                    ev.append([lab,name,i,src,n,y,u])
                assert len(v.get('U7',[]))==sum(c[7]for c in v.get('C7',[]))
                out.append([lab,name,v])
                print(lab,name,take(v),len(v.get('U7',[])),newly)
    assert ct['hard']>0 and ct['reproduced']>=10
    save(f'check/chance{tag}.gz',dict(c=ct,rows=out,proof=ev));print(ct)
def pilot7(tag,n,b):
    pins();n=int(n);b=int(b)
    a=group('pilot');at=elapsed();d=OUT/'chance'/f'{tag}-{b}'
    conf=plans7();save(d/'plan.json',dict(n=n,b=b,arms=conf,engine=tag))
    def worker(w,items):
        with serve(tag)as p:
            play(p,a[0],0,0,8)
            for ix in items:
                f=d/f'{ix}.gz'
                if f.is_file():continue
                i=ix%24;k=ix//24;r=a[i];key=limit_key(r,k)
                games={u:play(p,r,key,conf[u][0],b,exec_now=conf[u][1])for u in rotate(list(conf),ix)}
                assert old.tape(games['B'])==old.tape(get(f'scan/{i}-{k}.gz')['games'][str(b)])
                pair(games['B'],games['root'])
                if take(games['after'])==None:assert old.tape(games['after'])==old.tape(games['signal'])
                else:pair(games['signal'],games['after'])
                save(f,dict(i=i,k=k,key=key,games=games))
                if ix%48==0:print(ix,round(elapsed()-at),watch())
    schedule(range(n),6,worker)
    data=[get(d/f'{i}.gz')for i in range(n)]
    results=[]
    for u,(opt,on)in conf.items():
        pairs=[(q['games']['B'],q['games'][u])for q in data]
        ts=[z for _,v in pairs for z in v.get('C7',[])]
        diff=[a['B'][0][0]-x['B'][0][0]for a,x in pairs]
        row=dict(tag=tag,variant=u,b=b,opt=opt,live=on,n=n,paid=mean(v['B'][0][0]for _,v in pairs),net=mean(diff),up=sum(i>0 for i in diff),down=sum(i<0 for i in diff),
           changed=sum(flat(a)!=flat(v)for a,v in pairs),dose=sum(v['B'][0][3]-a['B'][0][3]for a,v in pairs),ms=mean(v['wall']/1e6 for _,v in pairs),
           cpu=mean(v['cpu']/1e6 for _,v in pairs),seen=sum(z[5]for z in ts),nodes=sum(z[1]for z in ts),proof=sum(z[7]for z in ts),at_root=sum(take(v)!=None for a,v in pairs),
           novel=sum(z[8]for z in ts),hours_ms=sum(z[10]for z in ts)/n/1e6,menus=sum(z[13]for z in ts))
        results.append(row);print(u,row['changed'],sum(diff),row['up'],row['down'],round(row['ms']),row['proof'],row['novel'])
    table(f'CHANCE_{tag}_{b}.csv',results)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
