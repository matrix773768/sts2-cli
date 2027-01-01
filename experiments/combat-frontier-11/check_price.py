"""Independent first C extraction and replay for every priced commitment."""
from source11 import *
from swap_f6 import paired
from data11 import process,answers
def run(stage,part='0',parts='1'):
    verify('PICKS')
    timer=tick('verify'+stage+part,True);h.setup()
    lock=read(H/'fixedunion.gz')
    choose={'Plan16':(96,16,4),'Plus32':(8,32,6),'Tree4':(16,4,5)}
    n,count,offset=choose[stage]
    stats=Counter()
    with closing(Probe())as pr,closing(h.port.Paired())as obs:
        for row in lock['info'][:n][int(part)::int(parts)]:
            i=row['i'];k=row['root'];dest=W/'checks'/stage/(k+'.gz')
            if dest.exists():continue
            r,p,ws,k=lock['seq'][i];b=entry(r);j=len(p);frozen=read(W/'fixed'/(k+'.gz'))
            assert digest(W/'fixed'/(k+'.gz'))==row['sha']
            ticket=read(W/stage/(k+'.gz'))
            assert (ticket['i'],ticket['step'],ticket['id'],ticket['words'])==(i,j,r['id'],ws)
            seen=set();out=[]
            for y in ticket['rows']:
                a,u=y['a'],y['u'];tape=y['tape'];key=y['key']
                assert (a,u)not in seen and 0<=u<count and key==1120000000000000+offset*1000000000000+i*1000003+u*193
                seen.add((a,u))
                assert tape[:j+len(ws[a])]==p+ws[a]
                z=pr(b,tape,j,key,stage=='Plan16')
                frames=paired(obs,b,tape,j,key)
                assert z['end']==y['hp']==frames[-1]['settled']
                assert frames[j]['board']==frozen['q']['board']
                assert [x[1]for x in z['trail']]==[f['paid']for f in frames[1:]]
                assert [x[0]for x in z['trail']]==[f['detail'][v]for f,v in zip(frames,tape)]
                cuts=[t for t in process(z) if t[0]['i']>=j]
                start=None
                if cuts and stage=='Plan16':
                    obj,process_y=cuts[0]
                    s=obj['i']
                    if obj['d']:assert obj['d']['board']==frames[s+1]['board']
                    cost=sum(sum(max(0,x-y)for x,y in row['paid'])for row in frames[s+1:])-sum(max(0,x-y) for x,y in frames[s+1]['paid'][:obj['before']])
                    if len(cuts)<=4:assert int(round(process_y[8]*25))==cost
                    start=dict(c=obj['c'],idx=s,F=answers(obj)[0],process=process_y,n=obj['n'])
                    stats['cuts']+=1
                paid=[sum(max(0,x-y) for x,y in f['paid'])for f in frames[j+1:]]
                out.append(dict(a=row['take'][a],u=u,key=key,hp=y['hp'],win=int(y['hp']>0),s=y['s'],paid=sum(paid),
                     immediate=sum(paid[:len(ws[a])]),drinks=sum(d.startswith('DrinkPotion')for d,_ in z['trail'][j:]),
                     length=len(tape)-j,c=start,proof=sig([z['trail'],frames[-1]])))
                stats['tickets']+=1;stats['moves']+=len(tape)
            assert len(seen)==len(ws)*count
            store(dest,dict(root=k,info=row,rows=out));guard(False)
            if i%10==0:print(stage,k,stats,flush=True)
    log(H/f'verify{stage}_{part}_{time.time_ns()}.json',dict(start=timer,end=tick('verify'+stage+part),stats=stats))
if __name__=='__main__':run(*sys.argv[1:])
