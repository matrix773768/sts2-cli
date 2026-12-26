from guardqa5 import *
import choose5
WPOOL='ColorlessPotion'
WHITE=KINDS[103:118]+['Salvo','Equilibrium','Fasten']
def check(ver,tag,n):
    p=Probe('g3');m=Machine(ver);rng=random.Random(372136)
    seeds=iter(itertools.islice(masters('development'),63800,88700))
    counts=Counter();bad=Counter();total=0;menu=choose5.static_cards(WPOOL)
    for ix in range(n):
        enc=['TOADPOLES_WEAK',IDS[4],IDS[7],'FUZZY_WURM_CRAWLER_WEAK'][ix%4]
        inp=dict(seed=seed(next(seeds),0,0),init=True,control=dict(enc=enc,add=[],potions=[WPOOL]))
        root,state=choose5.begin(p,inp,WPOOL,'')
        pick=min((nm for nm in state['names']if nm in WHITE),key=lambda nm:counts[nm],default='Skip')
        counts[pick]+=1;trace=[]
        def choose(g,s,m,v,i):
            free=[a for a in v if a>=88]
            act=rng.choice(free if free and ix%3 else v);trace.append(g.label(act))
            return act,None
        out=dict(inp=inp,selected=state)
        try:
            y=choose5.commit(p,m,root,state,WPOOL,menu,pick)
            z=choose5.finish(p,m,y,choose);total+=len(trace);out['run']=z
            if ix%10==0:
                rt,st=choose5.begin(p,inp,WPOOL,'')
                yy=choose5.commit(p,m,rt,st,WPOOL,menu,pick)
                it=iter(r['action']for r in z['states'])
                assert z==choose5.finish(p,m,yy,lambda *a:(next(it),None))
        except (ValueError,KeyError,AssertionError,IndexError)as e:
            item=traceback.extract_tb(e.__traceback__)[-1];err=f'{pick}/{item.name}/{item.lineno}'
            bad[err]+=1;out.update(error=err,line=item.line,detail=str(e)[:1400],moves=trace)
            if sum(bad.values())<=6:print(ix,err,item.line[:66],str(e)[:116],flush=True)
        store(f'generated/tests/{tag}/{ix:05}.gz',out)
        if ix%200==0:print(ix,sum(bad.values()),now(),flush=True)
    p.close();m.close()
    print(n,total,bad.most_common(8),min(counts.values()),len(counts),now(),flush=True)
    store(f'generated/tests/{tag}.json',dict(ver=ver,total=n,moves=total,bad=bad,counts=counts,at=now(),src=hashfile(HOME/'whiteqa5.py')))
if __name__=='__main__':
    if sys.argv[1]=='test':check(*sys.argv[2:4],int(sys.argv[4]))
    if sys.argv[1]=='regress':exercise(sys.argv[2],sys.argv[3],itertools.chain(block_inputs(4),sample(3),regA(1)),promote)
