"""Developer decisions only. Never select variants on test outcomes."""
from native_trial import *
def outcome(r,arm):
    t=get('dev/'+arm+'-'+r['id']+'.gz')['result']
    return t
def compare(label,arms):
    lines=[]
    for arm in arms:
        seq=[]
        for j,r in enumerate(select(47)):
            c=outcome(r,'anchor/T')
            y=outcome(r,arm)
            notes=[z[-1]['resource']for z in y.get('log',[]) if 'resource'in z[-1]]
            tape=y['tape']
            off=next((k for k,(a,b)in enumerate(zip(c['tape'],tape))if a!=b),-1)
            edited=[x for x in notes if x['status']=='changed']
            if edited:
                z=edited[0]
                ix=z['at'];anchor=next(w[-1]for w in c['log']if w[0]==ix)
                m=next(w[-1]for w in y['log']if w[0]==ix)
                assert all(v==m[k]for k,v in anchor.items())
                assert z['original']==anchor['best']
            s=dict(j=j,cell=r['cell'],arm=arm,t=c['settled'],hp=y['settled'],gain=y['settled']-c['settled'],
               win=int(y['won'])-int(c['won']),off=off,checks=len(notes),edits=len(edited),diff_tape=int(tape!=c['tape']),
               Tms=c['whole']/1e6,ms=y['whole']/1e6,act=int(bool(edited)))
            seq.append(s)
        lines.extend(seq)
        print(arm,{k:sum(x[k]for x in seq)for k in ('gain','win','checks','edits','act','diff_tape')},'ms',round(statistics.mean(x['ms']for x in seq)),[(x['j'],x['gain'])for x in seq if x['gain']])
    save(W/(label+'.csv'),lines)
if __name__=='__main__':compare(sys.argv[1],sys.argv[2:])
