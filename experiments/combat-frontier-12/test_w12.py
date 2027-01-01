"""No action from this audit enters the real menu. Compare actual paths with equal edge caps."""
from witness12 import *
import evidence12 as ev
from collections import deque
@torch.inference_mode()
def run():
    m=ev.load()
    decoder=Decoder(m.w);blind=Decoder(m.w)
    for a,k in [(decoder,'w'),(blind,'blind')]:
        a.load_state_dict(torch.load(W/f'models/KB_120_full/{k}.pt',weights_only=True));a.eval()
    frozen={x['root']:x for x in read(W/'witness_dev.json')}
    results=[];counts=Counter()
    for k,d,s,f,qs,ans in tasks('dev'):
        root=sig(f[0]['b'])
        if root not in frozen:continue
        row=frozen.pop(root)
        assert row['prefix']==s
        i=row['idx'];q=qs[i];assert list(q)==row['q']
        paths,used,plays,lost,legal,stops=expand(f)
        good=set(row['hits']);start={paths[i][0]for i in good}
        assert good==set(ans[i]['hits'])
        orders={}
        def choices(j,mode):
            x=f[j]
            if j not in legal:return []
            options=legal[j]
            if mode=='catalog':return options
            if j not in orders:
                ask=residual(f,j,q,plays)
                parts=net.run(m,[x['b']],ctx(k),[[ask]])
                act=torch.tensor([[action(x,a,ask,lost[j],plays[j]) for a,u in options]],dtype=torch.float32)
                def ranked(head,off):
                    v=head(parts,act,off)[0]
                    return [options[i]for i in torch.argsort(v,descending=True,stable=True).tolist()]
                orders[j]=dict(blind=ranked(blind,True),requery=ranked(decoder,False))
            return orders[j]['requery'if mode=='fixed'else mode]
        by={}
        for mode in ['catalog','fixed','blind','requery']:
            ranking=choices(0,mode)
            best=[j for j,(a,n) in enumerate(ranking) if a in start]
            assert best
            queue=deque([(0,a,n)for a,n in ranking])
            attempts=[];calls=[]
            while queue and len(attempts)<12:
                parent,a,n=queue.popleft()
                attempts.append([parent,a,n])
                if n in good:break
                if mode=='fixed':
                    if parent==0:
                        # The original second slot is wasted if option 0 is ineligible.
                        child=next((x for x in legal.get(n,[])if x[0]==0),None)
                        if child:queue.appendleft((n,*child))
                        elif len(attempts)<12:attempts.append([n,0,None])
                elif n in legal:
                    calls.append([n,bool(f[n]['b']['choice']),list(residual(f,n,q,plays))])
                    queue.extendleft((n,a,y)for a,y in reversed(choices(n,mode)))
            ok=attempts[-1][-1]in good
            by[mode]=dict(rank=min(best)+1,first_cost=len(attempts) if ok else None,tries=attempts,calls=calls)
            counts[mode,'top1']+=min(best)==0
            counts[mode,'top4']+=min(best)<4
            for cap in (4,12):counts[mode,cap]+=ok and len(attempts)<=cap
        results.append(dict(**row,results=by))
    assert not frozen
    print(len(results),counts,flush=True)
    # Recheck the exercise independently from the accepted paths, including pending targets.
    import source11 as src
    src.h.setup()
    with closing(src.h.port.Paired()) as obs:
        checks=[]
        for r in results:
            for mode,z in r['results'].items():
                if z['first_cost']is None:continue
                path=[];j=z['tries'][-1][-1]
                while j:
                    parent,a,_=next(t for t in z['tries']if t[2]==j)
                    path.append(a);j=parent
                word=r['prefix']+path[::-1]
                frames=obs(**src.h.pv.hdr(battle(r['id'])),actions=word,init=True)
                assert sig(frames[len(r['prefix'])]['board'])==r['root']
                checks.append([r['root'],mode,word,sig(frames[-1])])
    print(len(checks),'cold',sum(c[1] for r in results for c in r['results']['requery']['calls']))
    save(W/'offline/w.gz',dict(results=results,cold=checks))
if __name__=='__main__':run()
