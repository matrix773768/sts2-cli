"""Reopen immutable tapes, no DP, verify native logs and evidence with a fresh worker."""
from decide import *
from play2 import host,slim
def native_pass(tag):
    lab=Lab();host.boot(K/'audit'/tag)
    designs=read(K/'design.json');count=Counter();prefix=defaultdict(Counter)
    def inspect(x,group):
        n=x['seed'];frames=lab(seed=n,init=True,actions=x['tape'])
        assert sha(raw(frames))==x['digest']
        c=Counter();g,h,hist=replay(n,frames,c)
        assert c==Counter(x['c'])and rid(g)==x['root']and h==x['loss']
        if 'parts'in x:
            assert [(list(path),p)for _,_,path,p in hist]==[(k,v)for k,v,l in x['parts']]
        key=DECKS[n//8%13] if group=='random'else group
        v=prefix[key];v.update(c);v['runs']+=1;v['max']=max(v['max'],c['step']);count[group]+=1
    for x in read(OUT/'random.gz'):inspect(x,'random')
    for i,a in cases():
        witnesses=read(OUT/f'witness/{cell(i,a)}.gz')
        assert {x['seed']for x in witnesses}=={seed(s,i,a)for s,j,_,_ in designs['witness']if j==i}
        for x in witnesses:inspect(x,'witness')
        evaluated={(row['master'],row['arm']):row for row in read(decision(i,a))}
        fresh=True
        for s,j,k,init in designs['pairs']:
            if j!=i:continue
            n=seed(s,i,a);r=read(rawfile(i,a,s));assert k==r['k'] and r['master']==s
            for arm in 'PW':
                row=evaluated.pop((s,arm));src=r[arm]
                assert row['root']==k and src['world']==n
                v=lab(seed=n,init=True,actions=src['tape']);c=Counter()
                assert sha(raw(v))==row['digest'] and sha(raw(v[0]))==r['init']
                if not a:assert r['init']==init
                g,cost,hist=replay(n,v,c)
                assert rid(g)==k and cost==row['loss']and c==Counter(row['c'])
                assert c['win']==row['win']and len(hist)==len(row['log'])
                for (off,start,path,pay),l in zip(hist,row['log']):
                    assert raw([off,start,path,pay])==raw([l[x]for x in ['off','start','act','paid']])
                    count['segments']+=1
                count['death']+=c['death'];count['fights']+=1;count['steps']+=c['step']
                if fresh:
                    w,_=host.play(n,arm);ret=slim(w)
                    for key in ('tape','status','end','steps','world'):assert raw(ret[key])==raw(src[key]),(i,a,arm,key)
                    for left,right in zip(ret['log'],src['log'],strict=True):
                        for key in ('scores','options','chosen','actor','score_only','step'):
                            assert raw(left.get(key))==raw(right.get(key)),(i,a,arm,key)
                    count['policy_regen']+=1
            fresh=False
        assert not evaluated
        print(cell(i,a),count['fights'],flush=True)
    lab.close();print(count)
    assert list(map(count.get,('witness','random','fights','death','policy_regen','segments')))==[481,491,8130,20,160,36945]
    put(K/'native-review.json',dict(now=now(),count=count,prefix=prefix))
if __name__=='__main__':native_pass(sys.argv[1])
