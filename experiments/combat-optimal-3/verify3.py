"""Cross-check light tables from the sealed identities and the cold native replays."""
from tables3 import *
def near(x,y):assert abs(float(x)-float(y))<1e-10,(x,y)
def identity():
    o=read(K/'open.json');m=read(K/'lock.json');f=m['fill_before_confirmation']
    assert hashfile(D/'LOCK.json')==hashfile(K/'lock.json')and m['open']==hashfile(K/'open.json')
    if not (K/'closed.json').exists():
        assert git('rev-parse','HEAD')==o['commit']==m['parent'] and git('branch','--show-current')==o['branch']
        assert not git('diff','--cached','--name-only')
        def others(s):return [x for x in s.splitlines()if 'combat-optimal-3/'not in x]
        assert others(o['status'])==others(git('status','--porcelain','--untracked-files=all'))
    assert source(KIT)==o['kit']and source(K2/'build/h2/source')==o['engine']
    for name,v in o['rules'].items():assert source(CORE/name/'src')==v
    for root,checks in [(X,f['source_hashes']),(A,f['policy_hashes']),(K/'pilot',f['pilot_costs'])]:
        for p,h in checks.items():assert hashfile(root/p)==h,p
    assert source(K/'build/v1/source')==read(K/'build/v1/meta.json')['source']
    assert hashfile(native())==m['native']and hashfile(K/'design.json')==f['lists_and_namespaces']
    for meta in (K/'build').glob('*/meta.json'):
        if meta.parent.name!='v1':assert hashfile(meta.parent/'dp.exe')==read(meta)['binary']
    items=read(K/'design.json');s=[x[0]for group in items.values()for x in group]
    assert len(s)==len(set(s)) and not set(s)&{x[0]for lst in read(ONE/'design.json').values()for x in lst}
    assert len(items['pairs'])==361 and read(ONE/'lock.json')['sampling']['configs']==m['cfg']
def replay_other():
    lab=Lab();count=Counter()
    def load(x):
        n=x['seed'];v=lab(seed=n,init=True,actions=x['tape'])
        assert sha(raw(v))==x['digest']
        c=Counter();g,l,h=replay(n,v,c)
        assert rid(g)==x['root']and l==x['loss']
        if 'c'in x:assert c==Counter(x['c'])
        return c,h
    for x in read(OUT/'random.gz')+read(OUT/'randomT.gz'):
        c,h=load(x);count['random']+=1;count['random_steps']+=c['step']
    for i,a in cases(True):
        w=read(OUT/f'witness/{cell(i,a)}.gz')
        assert {x['seed']for x in w}=={seed(s,i,a)for s,j,k,h in read(K/'design.json')['witness']if i==j}
        for x in w:
            c,h=load(x);assert c['win']and [(list(p),m)for j,st,p,m in h]==[(p,m)for p,m,l in x['parts']]
            count['witness']+=1;count['witness_steps']+=c['step']
    for x in read(K/'swap/pairs.gz'):
        c,h=load(x);assert x['win']==c['win'];count['reversed']+=1
    lab.close();return count
def totals():
    vals={};byroot=defaultdict(F);prob=defaultdict(F);count=Counter();samp=rows('SAMPLES')
    for h in rows('OPENING'):
        k=int(h['i']),int(h['a']),h['root'];prob[k]+=F(h['weight'])
        assert h['pick']in h['proven'].split('|')and not h['possible']
        byroot[k]+=F(h['weight'])*F(h['value'])
    for row in rows('ROOTS'):
        i,a,k=int(row['i']),int(row['a']),row['root']
        assert F(row['lower'])==byroot[i,a,k]==F(row['upper'])and prob[i,a,k]==1
        vals[i,a]=vals.get((i,a),F(0))+F(row['lower'])*F(row['weight'])
    assert len(prob)==508 and set(vals)==set(cases(True))
    for m in csv.DictReader((KIT/'matrix.csv').open()):
        i=IDS.index(m['enc']);a,b=CARDS.index(m['a'])+1,CARDS.index(m['b'])+1
        assert [vals[i,k] for k in (0,a,b)]==[F(m[k])for k in ('V0','Va','Vb')]
    assert vals[0,28]==F(639689,99225)and vals[0,0]==F(20848936931,2772521136)
    samples=defaultdict(list);dead=Counter();dec={(int(r['i']),int(r['a']),r['arm']):r for r in rows('DECISIONS')}
    for r in samp:
        i,a,s=int(r['i']),int(r['a']),int(r['master'])
        assert int(r['seed'])==seed(s,i,a);samples[i,a].append((r['root'],s,r))
    estimates={}
    for i,a in cases(True):
        f=file(i,a);rv=read(review(i,a))
        assert rv['sha']==hashfile(f)
        assert sum(map(F,rv['reader']['v'].values()))/len(rv['reader']['v'])==vals[i,a]
        count['graph']+=rv['witness'];count['draw']+=rv['reveals']
        raw_rows=sample(i,a);d={(y['master'],y['arm']):y for y in raw_rows};z=read(bestfile(i,a))
        stat=defaultdict(list)
        for y in z:
            x=d.pop((y['master'],y['arm']))
            for field in ['digest','loss','win','root','c']:assert y[field]==x[field]
            hist=[[p['off'],p['start'],p['act'],p['paid']]for p in y['log']]
            assert sha(raw(hist))==x['history']
            for p in y['log']:
                assert F(p['lo'])==F(p['hi'])==F(p['Q'][0])-F(p['value'])>=0 and p['Q'][0]==p['Q'][1]and p['value']==p['upper']
            stat[y['arm']]+=y['log']
            count['replayed']+=1;count['regen']+=x['regen'];count['steps']+=x['steps']
        assert not d
        assert [(k,s)for k,s,_ in samples[i,a]]==sorted((k,s)for s,j,k,h in read(K/'design.json')['pairs']if j==i)
        for arm in 'PW':
            x=sorted([r for r in raw_rows if r['arm']==arm],key=lambda r:(r['root'],r['master']))
            for r,(k,s,item)in zip(x,samples[i,a],strict=True):
                assert r['master']==s and r['root']==k and r['loss']==int(item[arm])and 1-r['win']==int(item['death'+arm])
            dead[i,a,arm]=sum(1-r['win']for r in x)
            y=np.array([r['loss']for r in x]).reshape(len(roots(i)),-1)
            estimates[i,a,arm]=y;row=dec[i,a,arm]
            near(row['mean'],y.mean());assert int(row['deaths'])==dead[i,a,arm]
            count['segments']+=len(stat[arm])
            assert int(row['miss'])==sum(F(p['lo'])>0 for p in stat[arm])==sum(int(row[k])for k in ('available','absent','deviated','unclear'))
            near(row['per_fight'],sum(F(p['lo'])for p in stat[arm])/len(x))
    assert count['replayed']==16440 and count['segments']==79299 and count['regen']==296
    for key in ['MARGINAL','PAIR','RANK']:
        for row in rows(key):
            i=int(row['i'])
            if key=='MARGINAL':
                a,b,ab=[int(row[k])for k in ('have','take','after')]
                if row['group']in ('second','third'):assert sorted(COMB[a]+COMB[b])==list(COMB[ab])
                pos=[a];neg=[ab];exact=F(row['m'])
            elif key=='PAIR':
                a,b,ab=[int(row[k])for k in ('a','b','ab')]
                assert COMB[ab]==(a-1,b-1)
                pos=[a,b];neg=[0,ab];exact=F(row['I'])
                assert int(row['forced'])==int(vals[i,a]+vals[i,b]<vals[i,0])
                assert exact==F(row['mb'])-F(row['gb'])==F(row['ma'])-F(row['ga'])
            else:
                a=int(row['have'])
                def option(k):return COMB.index(tuple(sorted((a-1,k-1))))if k else a
                pos=[option(int(row['left']))];neg=[option(int(row['right']))];exact=F(row['exact_left_minus_right'])
            assert exact==sum(vals[i,j]for j in pos)-sum(vals[i,j]for j in neg)
            for arm in 'PW':
                y=sum(estimates[i,j,arm]for j in pos)-sum(estimates[i,j,arm]for j in neg)
                g,n=y.shape
                idx=np.random.default_rng(310000+i).integers(n,size=5000*g*n).reshape(5000,g,n)
                tmp=sum(y[j][idx[:,j,:]].sum(axis=1)for j in range(g))/(g*n)
                l,u=np.percentile(tmp,[2.5,97.5])
                near(row[arm],y.mean());near(row[arm+'_lo'],l);near(row[arm+'_hi'],u)
                if any(dead[i,j,arm]for j in pos+neg):assert row[arm+'_bias']==''and row[arm+'_scope']=='censored'
                else:
                    near(row[arm+'_bias'],float(exact)-y.mean());near(row[arm+'_bias_lo'],float(exact)-u);near(row[arm+'_bias_hi'],float(exact)-l)
                    assert int(row[arm+'_reverse'])==int((exact>0 and u<0)or(exact<0 and l>0))
            count[key]+=1
    return count
if __name__=='__main__':
    identity();out=totals();print(out,now(),flush=True)
    out.update(replay_other());print(out,now(),flush=True)
    if '--record'in sys.argv:
        put(K/'confirmed.json',dict(cells=148,scope='L+ 105 and B 3 plus triples',lock=hashfile(K/'lock.json'),tests=hashfile(OUT/'tests.json')))
        put(K/'review-final.json',dict(counts=out,tables={p.name:hashfile(p)for p in D.glob('*.csv')}))
