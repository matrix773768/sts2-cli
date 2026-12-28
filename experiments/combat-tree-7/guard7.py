"""Deliberately break certificates and public-state handoff; these are diagnostics only."""
from compare7 import *
from attest7 import inspect,root
from copy import deepcopy
import verify6
def checks(tag):
    pins();cases={};count=Counter();log=[]
    with serve(tag)as p,ref()as alt,old.serve('v1',MODELS)as base,old.serve('v35p')as tr,pilot.serve('c')as p6:
        for i in [0,4,11,16]:
            r=group('pilot')[i];key=limit_key(r,0)
            for m,b in CONF.values():
                v=game(p,r,key,param(),b,m)
                x=old.play(base,r,key,m,b)
                assert old.tape(x)==old.tape(v)and x['B']==v['B'];trace(tr,r,key,v)
                # The charge-only arm without debiting should never change a decision.
                w=script(p,r,key,-263,b,m)
                assert old.tape(w)==old.tape(v)and w['B']==v['B']
                count['neutral']+=1
                if b==58:
                    u=pilot.game(p6,r,key,R6PLAN)
                    y=joint(p,r,key,param());cross(v,y)
                    assert old.tape(u)==old.tape(y)and u['B']==y['B']
                    count['legacy']+=1
        for lab,r,s,b,_ in diag():
            if lab not in ('53','478','392-1520','392-1520+2','dev1-2-12-2'):continue
            z=exact_low();x=game(p,r,0,z,b,s=s)
            rd=Reader(alt,r)
            if lab=='53':
                t=joint(p,r,0,z,b,s=s)
                assert t['T'][0][4]==6
                price,_,_,_=verify6.attest(p6,alt,r,s,R6PLAN,'E',t['J'][0])
                log.append([lab,price])
                continue
            if lab=='478':
                assert take(x)==None and take(joint(p,r,0,z,b,s=s))==None
                count['ties']+=1
                continue
            j=x['J7'][-1];assert take(x)==0
            zero=game(p,r,0,param(post=0,pre=0),b,s=s)
            assert take(zero)==None and not zero.get('J7')
            count['zero']+=1
            v=game(p,r,0,z,b,0,3,s,2)
            out=inspect(base,rd,s,v,z,b,0,True)
            count.update(out['counts'])
            bad=[]
            def reject(name,mut):
                y=deepcopy(v)
                mut(y)
                try:inspect(base,rd,s,y,z,b,0,True)
                except (AssertionError,IndexError,OverflowError):bad.append(name);return
                raise AssertionError('accepted corrupt '+name)
            reject('missing table row',lambda u:u['V'].pop())
            reject('strict HP',lambda u:u['J7'][0].__setitem__(24,u['J7'][0][17]))
            reject('price',lambda u:u['J7'][0].__setitem__(11,10000*Q))
            reject('tamper fixed step',lambda u:u['J7'][0].__setitem__(6,0))
            def damage(u):
                k=next(row for row in u['V']if row[7:]==s and row[0:2]==j[19:21])
                k[2]=255
            reject('illegal move',damage)
            if lab=='392-1520':
                assert j[2]==5 and j[6]==x['T'][0][1]and j[10]<=j[16]<j[11]
                reject('missing shadow',lambda u:u.pop('Y'))
            if lab=='392-1520+2':
                # Remove one least likely nonterminal state, keeping row counts plausible.
                a=Read(rd,v,True);a.upper((*j[19:21],tuple(s)))
                k,y=next((k,y) for k,y in a.graph.items() if len(y[4])>1)
                b0,t0,_=k;rare=min((x for x in y[4]if not won(x)),key=y[4].get)
                def erase(u):
                    w=next(row for row in u['V'] if row[:2]==[b0-1,t0-y[2]]and tuple(row[7:])==rare)
                    u['V'].remove(w);u['M7'][0][2]-=1
                reject('rare positive branch',erase);a.finish()
            count['negative']+=len(bad)
            def native(s0,jj,hp):
                return ask(p,r,'native7',[*old.cfg(0,b),jj,*(z if jj==0 else []),hp,*s0])
            at=j[17]
            if at>0:
                w=native(s,0,at);assert w['T'][0][4]==0 and old.tape(w)==old.tape(zero)
                count['life_refusal']+=1
            w=native(s,0,at+1)
            assert w['T'][0][4]==j[2] and w['J7'][-1][6:24]==j[6:24]
            count['life_plus']+=1
            # Inject another valid public state as an unexpected observation, not a hidden outcome.
            wrong=r['state']
            y=native(wrong,1,at+1)
            assert y.get('F7')==[[1,1]]and y['T'][0][4]==0
            again=native(s,2,at+1)
            assert not again.get('J7') and not again.get('F7')and old.tape(again)==old.tape(zero)
            count['retire']+=1
            cases[lab]=dict(check=out,negative=bad,wrong=y,retired=again)
    assert count['life_refusal'] and count['negative']>=17
    print(count);save('check/guard-'+tag+'.gz',dict(cases=cases,c=count,prior=log))
if __name__=='__main__':checks(sys.argv[1])
