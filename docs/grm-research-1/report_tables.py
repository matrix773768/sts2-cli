"""Read-only cross-tabs from the existing signed transcripts after reveal. No new predictions."""
from lab import *
from api import *
from lesson import expert,EXPR
from verify_release import local_recount
from statistics import mean
def report():
    assert js('readback.json')['rows']==js('revealed.json')['verified']
    cfg=js('freeze.json');h=D/'accept'
    seals=js(h/'scores.json')['files'];actions=js(h/'predictions.json')['files']
    assert digest_ok()
    pool=unpack(D/'vault/data.gz')
    demos=unpack(D/'visible/training.gz')
    def combo(q,w):return (*q[3:],w[3]if q[3]==5 else -1)
    known={combo(q,w)for _,q,w,y,c in demos}
    stems={tuple(q)for _,q,w,y,c in demos}
    cases=[];controls=[];names=[];indices=[];keep=set();flags=[];empties=[]
    g=defaultdict(list);offset=0;patterns=defaultdict(set);terms=defaultdict(list)
    def read(arm,seed,point,request):
        path=h/'scored'/arm/str(seed)/str(point)/(request+'.npz')
        rawfile=h/'output'/arm/str(seed)/str(point)/(request+'.gz')
        assert fh(path)==seals[path.relative_to(h).as_posix()]
        assert fh(rawfile)==actions[rawfile.relative_to(h).as_posix()]
        return get_np(path),unpack(rawfile)['code']
    for k in sorted(pool['panel']):
        for q,w,v in pool['panel'][k]:
            if k.startswith(('early|','late|')):
                z=combo(q,w)
                assert tuple(q)not in stems
                l=len(indices);indices.append(offset)
                g[z].append(l);cases.append(tuple(q))
                names.append(k);empties.append(v==EMPTY)
                flags.append(z in known)
                patterns[tuple(q)].add(z)
            offset+=1
    assert len(indices)==10560 and len(set(cases))==6303
    new=np.logical_not(flags);empties=np.array(empties)
    two=np.array(['|two-'in k for k in names])
    late=np.array([k.startswith('late')for k in names])
    ckeys=sorted(g);details=[];sheets=[];signatures=[];sensitivity=[];memory=[];hists=[];metrics=[]
    totals=local_recount(X)
    for arm in cfg['arms']:
        hit={};valid={};code_stats=Counter()
        for s in cfg['seeds']:
            v,codes=read(arm,s,cfg['steps'][-1],'general')
            hit[s]=v['hit'][indices];valid[s]=v['m'][indices,1]==0
            assert np.all(~hit[s]|valid[s])
            code_stats.update(tuple(codes[i])for i in indices)
            for label,select in [('all',np.ones_like(new)),('seen',~new),('novel',new),('one',~two),('two',two),('early',~late),('late',late),('empty',empties),('feasible',~empties),('novel_feasible',new&~empties),('novel_empty',new&empties)]:
                tabs=v['m'][indices,:][select];correct=hit[s][select]
                details.append(dict(arm=arm,seed=s,cut=label,n=len(tabs),hit=correct.sum(),valid=(tabs[:,1]==0).sum(),invalid=(tabs[:,1]!=0).sum(),wrong_valid=((tabs[:,1]==0)&~correct).sum(),look=tabs[:,7].sum(),op=tabs[:,2].sum(),reads=tabs[:,3].sum(),cells=tabs[:,4].sum(),work=tabs[:,5].sum()))
        correct=np.stack(list(hit.values()))
        valid=np.stack(list(valid.values()))
        assert totals[arm]==[int(correct.sum()),correct.size]
        keep0=[]
        for key in ckeys:
            sel=g[key]
            v=correct[:,sel]
            keep0.append(v.mean())
            controls.append(dict(arm=arm,relation=REL[key[0]],guard=GUARD[key[1]],domain=DOMAIN[key[2]],reduction=RED[key[3]],observation=key[4],seen=int(key in known),distinct_asks=len({cases[i] for i in sel}),cells=len({names[i] for i in sel}),roots=len(sel),n=v.size,hit=v.sum(),valid=valid[:,sel].sum(),accuracy=v.mean()))
        by_question=defaultdict(list)
        for j,key in enumerate(cases):by_question[key].append(j)
        qavg=mean(float(correct[:,v].mean())for v in by_question.values())
        novel=[keep0[j]for j,t in enumerate(ckeys)if t not in known]
        observed=[keep0[j]for j,t in enumerate(ckeys)if t in known]
        sensitivity.append(dict(arm=arm,total_contexts=len(ckeys),train_contexts=len(known),novel=len(novel),seen=len(observed),exact_contexts=sum(t==1. for t in keep0),root_macro=correct.mean(),context_macro=mean(keep0),seen_macro=mean(observed),novel_macro=mean(novel),unique_query_macro=qavg,submitted_programs=len(code_stats)))
    tr=readtab('exam-transitions');h0=readtab('exam-histories')
    for arm in cfg['arms']:
        for panel in ('early','familiar','fresh'):
            r=next(x for x in tr if x['arm']==arm and x['panel']==panel and x['seed']=='all' and x['first']=='2048'and x['second']=='12288')
            sets={a['bits']:int(a['count'])for a in h0 if a['arm']==arm and a['panel']==panel}
            always=sets.get('11111',0)
            recovered=sum(v for k,v in sets.items()if k.startswith('1')and k.endswith('1')and '0'in k)
            assert always+recovered==int(r['retain'])and sum(sets.values())==int(r['n'])
            hists.append(dict(**r,always=always,recovered=recovered,first_to_last=int(r['post'])-int(r['pre'])))
    for name in ['recall','common-errors','recognized']:
        rows=readtab('exam-'+name)
        out=[]
        idx=defaultdict(Counter)
        for r in rows:
            group=(r['arm'],r.get('step','both'),r['shots'],r['part'])
            for col in ('raw_n','n','pre','post','retain','lost','gained','neither','answers','normalized'):
                if col in r:idx[group][col]+=int(r[col])
        for k,counts in idx.items():out.append(dict(arm=k[0],origin=k[1],n_obs=k[2],panel=k[3],**counts))
        sheets.append(('pooled-'+name,out))
    base=readtab('exam-inference')
    for arm in cfg['arms']:
        for group in ('general','adapt','all'):
            cat=[r for r in base if r['arm']==arm and (group=='all'or (r['job']=='general')==(group=='general'))]
            x={k:sum(int(r[k])for r in cat)for k in list(cat[0])[4:]if k not in ['elapsed','adapt_s']}
            metrics.append(dict(arm=arm,panel=group,packets=len(cat),seconds=sum(float(r['elapsed'])for r in cat),prepare=sum(float(r['adapt_s'])for r in cat),**x))
    for word in cfg['words']:
        sp=unpack(h/('train'+word+'.gz'))[0];q,s,c=sp
        phrase=EXPR[int(word)].split()
        assert tuple(c)==expert(Question(*q),s)
        full=[OP[a]for a in c]
        assert full[:len(phrase)]==phrase
        terms=pool['adapt'][word]
        rest=sum(len(z)for k,z in terms.items()if k!='support')
        for arm in cfg['arms']:
            for step in (2048,12288):
                for seed in cfg['seeds']:
                    v,code=read(arm,seed,step,'w%s-1'%word)
                    starts=sum(any(qt[j:j+len(phrase)]==c[:len(phrase)] for j in range(len(qt)-len(phrase)+1))for qt in code[:rest])
                    memory.append(dict(arm=arm,seed=seed,step=step,word=word,question=','.join(map(str,q)),bit=s,demonstration=' '.join(full),actions=len(full),target=' '.join(phrase),target_actions=len(phrase),n=rest,submitted_containing_raw_segment=starts,valid=int((v['m'][:rest,1]==0).sum()),hit=v['hit'][:rest].sum()))
    sheets+=list(zip(('contexts','flags','retention','weighting','one-shot','inference'),(controls,details,hists,sensitivity,memory,metrics)))
    print(put('report-verified.json',dict(script=fh('report_tables.py'),input=fh('readback.json'),release=fh('revealed.json'),files={k:table('report-'+k,v)for k,v in sheets})))
def digest_ok():
    v=js('plan.json')
    return fh(D/'vault/data.gz')==v['vault']['data']and fh(D/'visible/training.gz')==js('visible.json')['files']['training']
if __name__=='__main__':
    with job('statistics-readback'):report()
