"""Offline diagnostic. Reproduce frozen features from replayed Plan, then increase planner work."""
from arena_f10 import *
from vectors10 import load
from flow10 import roll
import gc
class Larger(j.Joint):
    def final(self,pick,scores,reason):
        if self.q['step']==target:
            scratch.append((self.q,self.words,endpoints(self),[[short(z)for z in row]for row in self.boards],pick))
        return f7.PhaseAware.final(self,pick,scores,reason)
def noncache(pack):
    return [[{k:x for k,x in t.items()if k!='hit'}for t in row]for row in pack]
def run(part='0',parts='1'):
    global target
    tick('deep'+part,True);verify('PREDICT')
    jobs,mat=load('fixed');idx=book()
    todo=[(r,x,prefix(idx[r['case']]),get(W/'features'/(r['root']+'.gz'))) for i,(r,x)in enumerate(zip(jobs,mat))
          if i%int(parts)==int(part)and not (W/'high'/(r['root']+'.gz')).exists()]
    with ExitStack()as ctx:
        pipe=ctx.enter_context(closing(Flow()))
        e=ctx.enter_context(closing(n.start()));public7.dispatch=Larger
        for i,(r,x,b,original)in enumerate(todo):
            target=r['step'];scratch.clear()
            w=e.run(b,j.cfg('Plan'))['world']
            q,words,known,cols,old=scratch[0];assert len(scratch)==1 and len(cols)>=2
            assert words==r['words'] and old==r['methods']['Plan']and w['tape'][:target]==r['prefix']
            pipe.clear()
            small,ns=compute(pipe,cols[:2]);z=make(q,words,known,cols[:2],small)
            # The live F9 calendar and wake law include tuples. Compare as wire arrays.
            assert sig(noncache(small))==sig(noncache(original['flows']))
            assert {k:v for k,v in z.items()if k!='flows'}=={k:v for k,v in original.items()if k!='flows'}
            assert np.array_equal(np.concatenate(encode(z),axis=1),x)
            pipe.clear();t=time.perf_counter_ns()
            pack=[];split=0
            for col in cols:
                row=[]
                for y in col:
                    o=dict(score=None,reason='cap') if 'error'in y else estimate(pipe,y,MAIN,'both',40000)
                    if o['score']!=None and 'wire'in o:o['series']=pipe.trace[o['wire']]
                    row.append(o)
                pack.append(row)
                if len(pack)==2:split=time.perf_counter_ns()-t
            log(W/'high'/(r['root']+'.gz'),dict(root=r['root'],low=ns,high=time.perf_counter_ns()-t,pair=split,
                 columns=cols,flows=pack,keys=sig(q['board'])))
            tick('deep'+part)
            if i%10==0:print(part,i,len(todo),flush=True)
        assert not e.identity()['denied']
        log(H/('deep'+part+'_'+str(time.time_ns())+'.json'),dict(identity=e.identity(),finish=guard()))
scratch=[]
def stats():
    from study_f10 import measurements,gap,avg
    y=measurements('fixed')
    out=[];summary=[]
    for r in get(W/'fixed.gz'):
        k=r['root'];e=get(W/'high'/(k+'.gz'))
        assert e['keys']==r['base']
        orig=get(W/'features'/(k+'.gz'))['flows'];v=y[k]
        quotes={}
        for level,series in [('live',orig),('two40',e['flows'][:2]),('wide40',e['flows'])]:
            d=roll(series,range(r['n']));complete=len(d)==r['n']
            pick=max(d,key=lambda a:round(d[a],7))if complete else -1
            if level=='live'and complete:assert r['methods']['Direct']==pick
            costs=e[dict(live='low',two40='pair',wide40='high')[level]]
            quotes[level]=d
            out.append(dict(root=k,level=level,columns=len(series),total=r['n'],quoted=len(d),pick=pick,full=int(complete),
                ns=costs,measured=int(pick in v),gapToPlan=gap(v,pick,r['methods']['Plan'])if pick in v else ''))
        for i,j in itertools.combinations(sorted(v),2):
            if not all(i in d and j in d for d in quotes.values()):continue
            summary.append(dict(root=k,a=i,b=j,delta=gap(v,i,j),**{name:round(d[i]-d[j],6)for name,d in quotes.items()}))
    table('PRECISION',out);table('LIKE-PAIRS',summary)
    print(Counter((v['level'],v['full'])for v in out),len(summary))
if __name__=='__main__':
    gc.disable()
    if sys.argv[1]=='stats':stats()
    else:run(*sys.argv[1:])
