"""Independent tamper suite. All mutations are in memory and fail closed."""
from hub7 import *
from truth7 import audit,validate_native
import copy
def suite(folder,group,arm,name,rule=audit.early):
    jobs=[]
    for path in sorted((H/'jobs').glob(folder+'_*.json')):
        jobs.extend(row for row in get(path)['results']if row['mode']==arm)
    assert jobs and len(jobs)==len(panel(group))
    def target(condition):
        for row in jobs:
            z=get(W/row['origin']/arm/(row['id']+'.gz'))
            for k,l in enumerate(z['result']['world']['search_log']):
                if condition(l):
                    p=get(W/folder/row['proof']/(row['id']+'.gz'))
                    validate_native(z,p,rule)
                    return z,p,k
        raise RuntimeError('no test instance')
    def change(test,shape,fn):
        z,p,k=shape
        a=copy.deepcopy(z);b=copy.deepcopy(p)
        fn(a,b,a['result']['world']['search_log'][k])
        try:validate_native(a,b,rule)
        except (AssertionError,ValueError,KeyError,IndexError,TypeError)as exc:
            summary.append(dict(test=test,id=z['case']['id'],row=k,rejected=type(exc).__name__,detail=str(exc)[:90]));return
        raise AssertionError(test)
    summary=[]
    q=target(lambda l:l['f6'].get('pick',0)>0)
    change('settled',q,lambda a,b,l:a['result']['world']['settled'][0].update(hp=43210))
    change('binding',q,lambda a,b,l:b['native']['proof']['binding']['actions'].__setitem__(l['step'],'invalid'))
    change('inventory',q,lambda a,b,l:b['frames'][0]['board'].update(potions=['not present']*99))
    change('turn',q,lambda a,b,l:l.update(turn=l['turn']+1))
    change('winner',q,lambda a,b,l:l['f6']['result7'].update(pick=0))
    change('state mix',q,lambda a,b,l:b['frames'][l['step']+1].update(index=-1))
    change('seed',q,lambda a,b,l:l['f6']['result7']['steps'][0]['job']['keys'][0].__setitem__(0,91))
    change('leaf',q,lambda a,b,l:l['f6']['result7']['steps'][0]['evidence'][0][0].update(score=8080))
    change('counter',q,lambda a,b,l:l['f6']['network7'][0][0].__setitem__(0,999))
    term=target(lambda l:any(y.get('hp')is not None for t in l['f6'].get('result7',{}).get('steps',[])for c in t['evidence']for y in c))
    def double(a,b,l):
        s=next(y for t in l['f6']['result7']['steps']for c in t['evidence']for y in c if y.get('hp')is not None)
        s['score']-=5
    change('double charge',term,double)
    edge=target(lambda l:any(q.get('event')and q['prefix']+[q['reveal_action']]==l['f6']['commit']for q in l['prefixes']))
    def cross(a,b,l):
        j=l['step'];u=l['f6'];i=j+len(u['commit']);t=a['result']['world']['tape']
        u['commit'].append(t[i]if i<len(t)else 0)
    change('past reveal',edge,cross)
    # Ensure the exact barrier predicate rejects even when the whole command queue matches.
    try:audit.guard_path([1,3],[[1]],[1,3],0)
    except AssertionError as exc:
        assert str(exc)=='beyond-reveal'
        summary.append(dict(test='matching tape crosses barrier',id='generated',row=0,rejected='AssertionError',detail=str(exc)))
    else:raise AssertionError('guardrail')
    if q[0]['cfg'].get('design')=='complement':
        c=target(lambda l:l['f6'].get('result7',{}).get('reason')=='contest')
        def result(l):return l['f6']['result7']
        def order(a,b,l):
            t=result(l)['priority']
            next(iter(t.values()))[4]+=1
        def stream(a,b,l):
            for v in result(l)['steps'][2]['job']['keys']:v[0]+=80*10000000019
        def score(a,b,l):
            t=result(l);t['values'][0]+=.1
        change('priority',c,order)
        change('stream domain',c,stream)
        change('combination',c,score)
        change('sample gate',c,lambda a,b,l:result(l).update(reason='hold'))
        change('finalists',c,lambda a,b,l:result(l)['focus'].reverse())
        change('depth',c,lambda a,b,l:result(l)['steps'][-1]['job'].update(depth=1))
        def transport(a,b,l):
            t=result(l)['steps'][0]['transport']
            t[1]=t[0]+1
        change('compressed count',c,transport)
        if q[0]['cfg']['focus']=='full':
            dispatch=target(lambda l:bool(l['f6'].get('result7',{}).get('windows')))
            def mislead(a,b,l):
                h=result(l)
                h['windows'][str(h['base'])][1]['loss']+=8
            change('resource payment',dispatch,mislead)
    print(arm,len(summary))
    log(H/'jobs'/(name+'.json'),dict(variant=arm,report=summary))
if __name__=='__main__':suite(*sys.argv[1:])
