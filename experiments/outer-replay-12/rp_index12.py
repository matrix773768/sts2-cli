"""Metadata first, then enumerate actual FULL trajectory files without privileging late survivors."""
from domain12 import *
from rp_pool12 import PLAN,SOURCE,RULE,put5,poolmap,FIX
from rp_query7 import menu_windows,region
from rp_register7 import fast
from collections import Counter,defaultdict
import csv,gc,traceback
IDX=JOB/'nodes'
HIST12=JOB/'design/history.json'
def table(code,name):
    f=code/'results'/name
    assert sha(f)==read(code/'results/manifest.json')[name]
    return list(csv.DictReader(f.open(encoding='utf-8-sig')))
def prepare():
    dest=IDX/'metadata'
    jobs=[]
    def add(tag,seed,rows,h,expected):
        assert len(rows)==int(expected)
        if (dest/f'{tag}-{seed}.json.gz').exists():
            jobs.append(pin(dest/f'{tag}-{seed}.json.gz'));return
        slim=[]
        for i,r in enumerate(rows):
            assert r['index']==i and r['seed']==seed and r['arm']=='H'
            slim.append({k:r.get(k) for k in ('file','index','source','origin','inside','status','back','act','floor','tree')})
        jobs.append(put5(dest/f'{tag}-{seed}.json.gz',dict(tag=tag,seed=seed,rows=slim,hash=h)))
        print(tag,seed,len(rows),flush=True)
    pool=table(FIVE,'population.csv')
    rp2=old('paired/groups.json.gz',TWO)
    for v in pool:
        k=int(v['rp']);seed=int(v['seed'])
        if k==2:
            p=next(p for p in rp2 if p['arm']=='H' and p['seed']==seed)
            assert p['source']['sha256']==v['source']
        else:
            path=f'main/owners/H-{seed}.json.gz'
            repo={3:THREE,4:FOUR}[k]
            assert sha(repo/'results'/path)==v['source']
            p=old(path,repo)
        add('rp'+str(k),seed,p['rows'],v['source'],v['attempts'])
    supp=FIFTH/'study/supplement/done.json'
    fresh=table(FIVE,'fresh/search.csv')
    for ref in read(supp)['files']:
        z=fast(open_pin(ref));seed=z['seed']
        assert z['policy']==FIX and z['method']=='H'
        rows=[fast(open_pin(x)) for x in z['receipts']]
        v=next(t for t in fresh if int(t['seed'])==seed)
        assert z['spent']==float(v['spent']) and z['cap']==int(v['limit'])
        add('rp5',seed,rows,ref['sha256'],v['attempts'])
    assert len(jobs)==len(pool)+len(fresh)
    put5(HIST12,dict(refs=jobs,fifth=pin(supp),created=now().isoformat()))
def rec(ref,seed):
    x=fast(open_pin(ref))
    x=x.get('record',x)
    assert x['verified'] and x['identity']==FIX and x['seed']==seed and not x['result']['invalid']
    assert x['world']['status']==x['status'] and x['status'] in ('Death','Victory')
    return x
def lineage(rr,x,act3=False):
    while x['origin'] is not None and ((x['back'][0]==3) if act3 else x['source']=='evolve'):
        assert 0<=x['origin']<x['index']
        x=rr[x['origin']]
    return x['index']
def node(r,m,w,seed):
    s=r['ov_pre']
    deck=s['deck']
    names=sorted(x['kind'] for x in deck)
    cards=sorted(sig(x) for x in deck)
    # Full public state, without order, hidden identities, RNG and the actual choice.
    base={k:s[k] for k in ('act','ascension','belt','boss','floor','gold','hp','max','native_counters',
                          'phase','pos','potion_slots','potions','region','relics')}
    context=sig([cards,sorted(s['native_counters'],key=sig),s['max'],s['gold'],s['belt'],
           sorted([i,k] for i,k in zip(s['potion_slots'],s['potions']) if k=='FairyInABottle'),s['act'],s['region']=='Underdocks'])
    menu=[m['offers'],m['ench']]
    return dict(act=s['act'],floor=s['floor'],step=r['step'],region=region(s),names=names,deck=sig(cards),
        build=sig([cards,s['native_counters']]),context=context,public=sig([cards,base,menu]),input=sig([context,menu]),
        prefix=sig([seed,w['tape'][:r['step']]]),offers=[x[0] for x in m['offers']],choice=m['history'])
def index_one(arg):
    tag,seed,meta=arg
    path=IDX/tag/f'{seed}.json.gz'
    if path.exists():return pin(path)
    started=time.time()
    gate()
    if tag.startswith('rp'):
        rr=fast(open_pin(meta))['rows']
    elif tag.endswith(('-h','-hot')):
        rr=[fast(open_pin(v)) for v in fast(open_pin(meta))['receipts']]
    else:
        v=read(SOURCE/tag/f'{seed}.json')
        assert sha(PLAN)==v['split']
        rr=[dict(file=v.get('file'),index=0,source='natural',status=v['status'],inside=True,origin=None)]
    info=[];seen={};counts=Counter();faults=[]
    gc.disable()
    for x in rr:
        i=x['index']
        counts['raw']+=1
        if i%32==0:gc.collect()
        if not x['inside']:
            counts['excess']+=1;continue
        if x['status'] not in ('Death','Victory'):
            counts['technical']+=1;continue
        try:
            raw=rec(x['file'],seed)
            assert x['status']==raw['status']
            w=raw['world']
            main=lineage(rr,x)
            live=0
            accepted=0
            for a in (1,2,3):
                for r,m in menu_windows(w,a):
                    counts['appearances']+=1;live+=1
                    pk=sig([seed,w['tape'][:r['step']]])
                    if pk in seen:continue
                    o=node(r,m,w,seed)
                    assert o['prefix']==pk
                    seen[pk]=dict(o,owner=i,line=main,source=x['source'])
                    accepted+=1
            info.append(dict(index=i,ref=x['file'],line=main,direct=x['origin'] if x['origin']!=None else i,
                a3=lineage(rr,x,True),source=x['source'],menus=live,new=accepted,act=w['ov_end']['act'],
                floor=w['ov_end']['floor'],status=x['status'],entrance=len(w.get('rr_entries',[]))))
        except Exception:
            faults.append([i,traceback.format_exc()[-470:]])
    counts.update(recovered=len(info),fault=len(faults),physical=len(seen),
                  public=len({t['public'] for t in seen.values()}),unique=len({t['input'] for t in seen.values()}))
    if faults:print('fail',tag,seed,len(faults),faults[0],flush=True)
    return put5(path,dict(tag=tag,seed=seed,metadata=meta,trajectories=info,nodes=list(seen.values()),counts=counts,
        faults=faults,seconds=time.time()-started))
def idxset(group):
    return IDX/(group+'-index.json.gz')
def index(group,n):
    if idxset(group).exists():return
    if group=='old':
        if not HIST12.exists():prepare()
        refs=read(HIST12)['refs']
        tasks=[(p['path'].split('/')[-1].split('-')[0],int(p['path'].split('-')[-1].split('.')[0]),p) for p in refs]
    elif group in ('pilot-breed','main-breed'):
        tasks=[(x['arm'],x['seed'],x['ref']) for x in read(JOB/'study'/(group.split('-')[0]+'.json'))['rows']]
    else:
        tasks=[(group,x['seed'],None) for x in fast(SOURCE/group/'manifest.json.gz')['items']]
    t=time.time()
    result=list(poolmap(index_one,tasks,n,LOCK if group.startswith(('old','pilot')) else DATA,5 if group=='old' else 100))
    c=Counter()
    for v in result:c.update(fast(open_pin(v))['counts'])
    print(group,c,time.time()-t,flush=True)
    put5(idxset(group),dict(counts=c,refs=sorted(result,key=lambda v:v['path']),wall=time.time()-t))
if __name__=='__main__':
    for a in sys.argv[2:]:index(a,int(sys.argv[1]))
