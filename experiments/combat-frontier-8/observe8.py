"""Independent conditional replay. Outcomes and exposures are never fed back."""
from teacher8 import *
def features(x):
    b=x['board'];e=[s for s in b['enemies']if s['hp']>0]
    tags=Counter()
    for k in ('top','hand','discard','exhaust'):
        for c in b[k]:
            tags[k+'.'+c['kind']]+=1
    return dict(hp=b['hp'],turn=b['turn'],block=b['block'],energy=b['energy'],power=dict(b['powers']),
       tags=tags,enemies=[(s['kind'],s['hp'],s['block'],s['attack'],s['powers'])for s in e],
       stock=h.sig([b[k]for k in ('hand','top','bag','bottom','discard','exhaust')]))
def charge(a,b,t):
    names=[x['detail'][i] for x,i in zip(a,t)]
    return dict(turns=max(x['board']['turn']for x in a if 'board'in x)-a[0]['board']['turn'],
        paid=sum(max(0,l-r)for x in a[1:]for l,r in x['paid']),
        drinks=sum(k.startswith('DrinkPotion')for k in names),first=names[0])
def verify_all(family):
    h.setup();verify('PAIRS')
    roster=[m for m in get(W/'nominations.json')if family in m['groups']]
    bank={r['id']:b for r,b in subset('reserve')}
    t=tick('observed',True)
    with closing(h.port.Paired())as ob:
        for k,m in enumerate(roster):
            o=m['o'];n=o['n'];j=o['step'];b=bank[o['id']]
            dst=W/'observed'/family/(str(n)+'.gz')
            if dst.exists():continue
            src=W/'paired'/family/dst.name
            paid=get(src);assert paid['plan']==m
            N=48 if family=='T48'else 16
            root=None;sample=[];seen=set();others={}
            for z in paid['trials']:
                idx=z['a'];tape=o['prefix']+z['tape'];word=o['words'][idx]
                assert tape[j:j+len(word)]==word
                assert (idx,z['u'])not in seen
                seen.add((idx,z['u']))
                assert others.setdefault(z['u'],z['key'])==z['key']
                frames=paired(ob,b,tape,j,z['key']);f=frames[j:]
                assert [x['index']for x in frames[1:]]==tape and f[-1]['settled']==z['hp']
                if root is None:root=f[0]
                for name in ('board','deck','detail'):assert f[0][name]==root[name]
                item=dict(idx=idx,u=z['u'],end=h.sig(f[-1]),**charge(f,b,z['tape']))
                if z['u']==0 or family=='T48':
                    item['prefix']=f[:len(word)+1]
                sample.append(item)
            assert seen==set(itertools.product(m['test'],range(N)))
            log(dst,dict(sample=sample,base=root,source=digest(src)))
            if k%12==0:print(family,k,round(time.monotonic()-t['clock'],1),flush=True)
            tick('observed')
    log(H/('replayed'+family+'.json'),dict(begin=t,end=guard(),n=len(roster)))
if __name__=='__main__':verify_all(sys.argv[1])
